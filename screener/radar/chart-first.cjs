'use strict';
// node chart-first.cjs Enot-Market.html Enot.html
const fs=require('node:fs'),crypto=require('node:crypto');
let html=fs.readFileSync(process.argv[2],'utf8');
if(crypto.createHash('sha256').update(html).digest('hex')!=='a99a7d9b906fd4e7396c6adec8965a69930289241f3bc29ba023e4b2547e0ec2')throw Error('Unexpected input');
function change(a,b){
 if(html.split(a).length!==2)throw Error('Expected one match: '+a);
 html=html.replace(a,()=>b)
}
change('id="swLayer" type="checkbox" checked','id="swLayer" type="checkbox"');
change('СТРУКТУРА · ПИЛОТ','ГРАФИК · ПИЛОТ');

change('<span id="swFeed"', '<button id="swArchive" type="button">Архив BTC</button><span id="swFeed"');
change('Нажми на метку, чтобы сравнить две точки.','Разметку можно включить над графиком.');
change('id="swNote" aria-live', 'id="swNote" hidden aria-live');
change('<div class="swRule">Нажми на метку','<details style="padding:8px 18px;color:#b2c9df"><summary style="cursor:pointer">Как читать график и разметку</summary><div class="swRule">Нажми на метку');
change('Время на графике — UTC.</div>', 'Время на графике — UTC. Пунктиром отмечена открытая свеча, если доступны её данные. При просмотре истории и выборе метки обновление приостанавливается.</div></details>');
change("let active=false,timer,failures=0,requested=f;", "let active=false,timer,failures=0,requested=f,draft=null,history=false,lastMarketTime=null;");
// Label context. Reads the rows already on screen and what marks() returned; adds no point and changes no tag.
change("function info(){", `// Equal extremes closer than the width: marks() rightly leaves them without a point. Find the latest such place to say so.
function equalExtremes(v,w,low,from,to){
 const field=low?3:2;let found=null;
 for(let i=0;i<v.length;i++){
  const first=i,p=v[i][field];
  while(i+1<v.length&&v[i+1][field]===p)i++;
  if(first<w||i+w>=v.length||i<=from||i>=to)continue;
  let a=first,b=i,near=0,worse=false;
  for(let n=1;n<=w;n++)for(const j of [first-n,i+n]){
   const d=low?v[j][field]-p:p-v[j][field];
   if(d<0)worse=true;
   if(d===0){near=near||n;a=Math.min(a,j);b=Math.max(b,j)}
  }
  if(worse||!near)continue;
  const joined=found&&found.p===p&&found.b>=a;
  found={a:joined?found.a:a,b,p,near:joined?Math.min(near,found.near):near}
 }
 return found
}
function info(open=false){el('Note').hidden=!el('Layer').checked;
 const v=rows.slice(0,end),w=Number(el('Width').value),at=t=>stamp(t,true).slice(0,16),bar=i=>at(rows[i][0]);
 const context=(low,from,to)=>{
  const same=equalExtremes(v,w,low,from,to);
  return '\\nОкно расчёта '+symbol+'.P · '+frames[f]+': '+bar(0)+' — '+at(next(v.at(-1)[0],f))+' UTC, закрытых свечей '+end+'. Что было левее, расчёт не видит: при другой границе метка может смениться.'+
   (end<rows.length?' Более поздние свечи скрыты и не использованы.':'')+(open?' Открытая свеча '+at(next(v.at(-1)[0],f))+' не участвует.':'')+
   (same?'\\nРавные '+(low?'минимумы ':'максимумы ')+value(same.p)+' · '+bar(same.a)+' и '+bar(same.b)+' UTC. При ширине '+w+' точка не выбрана, метки нет. При ширине '+(same.near-1)+' точка здесь есть.':'')
 };`);
change("Пока нет подтверждённых точек на этом участке.'", "Пока нет подтверждённых точек на этом участке.'+context(el('Mode').value!=='high',end-43,end)");
change("L:'Опорный минимум',H:'Опорный максимум'", "L:'Первый подтверждённый минимум окна',H:'Первый подтверждённый максимум окна'");
change(" const when=i=>stamp(rows[i][0],true).slice(5,f.endsWith(\"s\")?19:16);\n", ` const known=i=>at(next(rows[i][0],f)),before=q.prev,kind=q.low?'минимум':'максимум';
 const latest=!current.some((m,k)=>k>chosen&&m.low===q.low);
`);
change("+'   '+(q.prev?value(q.prev.p)+' ('+when(q.prev.i)+') → ':'')+value(q.p)+' ('+when(q.i)+')'+(q.start!==q.i?' · равные свечи подряд':'')+'   ·   подтверждение '+stamp(next(rows[q.confirm][0],f),true)+' UTC'", `+' · '+value(q.p)+' · свеча '+bar(q.i)+' UTC'+(q.start!==q.i?' · равные свечи подряд':'')+
  '\\nМетка доступна с '+known(q.confirm)+' UTC, после закрытия свечей справа: '+(q.confirm-q.i)+'.\\n'+
  (before?'Сравнение только с предыдущей точкой: '+kind+' '+value(before.p)+' · свеча '+bar(before.i)+' UTC, доступен с '+known(before.i+q.confirm-q.i)+' UTC'+(before.i<end-42?', левее экрана':'')+'. Это не вывод о тренде.':'Сравнить не с чем: более раннего подтверждённого '+kind+'а в загруженном окне нет. Это не значит, что здесь начался тренд.')+
  context(q.low,before?before.i:-1,latest?end:q.i)`);
change("\n info()\n}", "\n info(showDraft)\n}");
change('L и H — первые опоры, EQL', 'L и H — первые точки загруженного окна, а не начало тренда, EQL');
change("el('Canvas').innerHTML=chart(v,f,current,chosen,42,pending);",`
 const showDraft=!!(active&&draft&&end===rows.length&&draft[0]===next(v.at(-1)[0],f));
 el('Canvas').innerHTML=chart(showDraft?v.concat([draft]):v,f,current,chosen,showDraft?43:42,pending,showDraft);
`);
change("count,pending=null){","count,pending=null,showDraft=false){");
change("const boxes=[];",`
 if(showDraft){
  const dx=x(n-1);
  pic+='<g data-open="1"><title>Текущая свеча ещё не закрыта</title><rect x="'+(dx-step*.46)+'" y="8" width="'+(step*.92)+'" height="376" stroke="#f4c775" fill="none" stroke-dasharray="4 4"/></g>';
 }
 const boxes=[];`);
change('function stopFeed(message){',`function clearDraft(){
 if(draft){draft=null;if(rows.length)render(false)}
}
function stopFeed(message){
 clearDraft();`);
change("if(!active)return;\n if(!document.hidden)", "if(!active)return;\n clearDraft();if(!document.hidden)");
change("active=true;\n el('Auto')", "history=false;active=true;\n el('Auto')");
change('if(!refresh&&cache.has(id))','if(!history&&!refresh&&cache.has(id))');
change("if(!refresh&&sym==='BTCUSDT'&&archive[period])", "if(history&&!refresh&&sym==='BTCUSDT'&&archive[period])");
change("const id=sym+'/'+period;", "const id=sym+'/'+period; if(history&&!refresh&&sym==='BTCUSDT'&&!archive[period]){el('Status').textContent='В архиве нет данных для '+frames[period]+'. Включи рынок.';return} if(refresh||sym!=='BTCUSDT'){if(history)note('Разовый снимок · автообновление выключено');history=false}");
// Owner decision 25.12.2026: M1 is the shortest working interval. One list feeds buttons, validation and market().
// Unknown periods stop before any state change, so a refused command leaves the chart and auto-refresh as they were.
change("const frames={'15s':'15 с','30s':'30 с',", "const frames={");
change("async function load(period,refresh=false){\n", `async function load(period,refresh=false){
 if(typeof period!=='string'||!Object.hasOwn(frames,period)){el('Status').textContent='Интервал не поддерживается. Доступны M1 и старше.';return}
`);
change('Секундные свечи собираются из сделок и требуют интернета. Для BTC на остальных интервалах доступен архив TradingView.','Самый короткий интервал — 1 минута. Для BTC доступен архив TradingView.');
// Defense in depth: market is internal, but it too must reject coerced object/array keys before reading time.
change("||!Object.hasOwn(frames,f))throw Error('Проверь тикер')", "||typeof f!=='string'||!Object.hasOwn(frames,f))throw Error('Проверь тикер или интервал')");
// Strictly decode every raw candle, including the open/future tail, before filtering.
// Never let Number(true), Number(['100']) or hexadecimal/whitespace strings become market prices.
// Keep the sampled-time boundary: a valid later candle can arrive while reading klines, but is not drawn.
change("async function market(symbol,f,read,signal){",String.raw`function decodeKlines(raw,f){
 if(!Array.isArray(raw)||raw.length>151)throw Error('Неверный массив свечей Binance');
 const out=raw.map(x=>{
  if(!Array.isArray(x)||x.length<7||!Number.isSafeInteger(x[0])||!Number.isSafeInteger(x[6])||next(x[0],f)!==x[6]+1)
   throw Error('Неверная строка или время закрытия Binance');
  const p=x.slice(1,5).map(v=>{
   if(typeof v!=='number'&&(typeof v!=='string'||!/^(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$/.test(v)))
    throw Error('Неверный тип цены Binance');
   return Number(v)
  });
  return [x[0],...p,x[6]]
 });
 validate(out,f);
 return out
}
async function market(symbol,f,read,signal){`);
change(`rows=validate(raw.filter(x=>x[6]<now).map(x=>{
   if(next(x[0],f)!==x[6]+1)throw Error('Проверь время закрытия');
   return [x[0],...x.slice(1,5).map(Number)]
  }),f)`, "rows=decodeKlines(raw,f).filter(x=>x[5]<now).map(x=>x.slice(0,5))");
change("const last=response.at(-1);","const last=decodeKlines(response,period).at(-1);");
change("last[6]>=serverTime","last[5]>=serverTime");
// Opaque fetch rejection can hide a legal/access/rate-limit refusal. Do not guess HTTP status
// or auto-retry a refusal whose permission and cooldown cannot be read. User can explicitly retry.
change("const response=await get(path,signal);",`let response;
   try{response=await get(path,signal)}
   catch(e){
    if(e?.name==='TypeError'&&!signal.aborted)
     throw Object.assign(Error('Ответ недоступен: сеть или политика доступа; код HTTP неизвестен. Автообновление не повторяет запрос. Проверь разрешённый доступ перед ручным запуском.'),{fatal:true,issue:'opaque'});
    throw e
   }`);
change("if(e.fatal||failures>=4)stopFeed('Связь не подтверждена · автообновление остановлено');",
 "if(e.fatal||failures>=4)stopFeed(e.issue==='opaque'?'Нет свежих данных · автообновление остановлено':'Связь не подтверждена · автообновление остановлено');");
change("stopFeed('Пауза · на экране сохранённый график')",
 "stopFeed(rows.length?'Пауза · на экране сохранённый график':'Пауза · график не загружен')");
// A deliberate one-shot Refresh after a stopped feed is a new snapshot, not automatic recovery.
change("note('Binance · получено на '+stamp(serverTime,true)+' UTC · каждые 10 с · разметка по закрытым свечам','#6be2bf')\n  }",
 "note('Binance · получено на '+stamp(serverTime,true)+' UTC · каждые 10 с · разметка по закрытым свечам','#6be2bf')\n  }else note('Разовый снимок Binance · автообновление выключено')");

// Freshness is mandatory for the graph as it already is for the radar's clock.
// The last *accepted* exchange-time watermark spans symbols/intervals in this tab.
change("if(path==='time')serverTime=response.serverTime;", `if(path==='time'){
    serverTime=response.serverTime;
    if(!Number.isSafeInteger(serverTime)||Math.abs(serverTime-Date.now())>90000)
     throw Error('Время Binance расходится с часами компьютера. Срез пропущен.');
    if(lastMarketTime!==null&&serverTime<lastMarketTime)
     throw Error('Время Binance вернулось назад. Срез пропущен.');
   }`);
change('let serverTime,price,seenTrades=false;', "let serverTime,price,openBar=null,seenTrades=false;");
change('price=Number(last[4])',`{
     openBar=last.slice(0,5);
     price=openBar[4]
    }`);
change('cache.set(id,data);setView',`draft=active?openBar:null;
  cache.set(id,data);setView`);
change("note('Проверяю данные Binance…');el('Price').textContent=''", "clearDraft();note('Проверяю данные Binance…');el('Price').textContent=''");
change("el('Status').textContent='';failures=0;", "lastMarketTime=serverTime;el('Status').textContent='';failures=0;");
change("if(job===ctrl)el('Status').textContent=sym", "if(job===ctrl)clearDraft();if(job===ctrl)el('Status').textContent=sym");
change("if(archive[f])setView(symbol,f,archive[f],'Архив TradingView');\nelse el('Status').textContent='Нажми «Обновить» для загрузки закрытых свечей Binance.';",`
el('Archive').onclick=()=>{
 pauseFeed();history=true;el('Symbol').value='BTC';
 el('Status').textContent='';
 note('Архив BTC · рынок выключен','#ffc36c');
 setView('BTCUSDT',archive[f]?f:'15m',archive[f]||archive['15m'],'Архив TradingView')
};
el('Auto').onclick();`);
// Keep one monotonic deadline across graph visibility, manual controls and symbols.
// A stopped feed is not a running timer; explicit restart cannot shorten the last 5xx wait.
change('history=false,lastMarketTime=null;', 'history=false,lastMarketTime=null,retryAt=0;');
change(" clearTimeout(timer);requested=period;\n if(active){", " clearTimeout(timer);requested=period;\n if(active&&document.hidden)return;\n if(active){");
change("  el('Status').textContent='Загружаю '+sym", `  const remaining=retryAt-performance.now();
  if(remaining>0){
   const seconds=Math.ceil(remaining/1000);
   el('Status').textContent='Временный отказ сервера · до следующего запроса не менее '+seconds+' с.';
   note(active?'Нет свежих данных · повтор через '+seconds+' с':'Пауза · ручной запрос пока отложен','#ffc36c');
   return
  }
  el('Status').textContent='Загружаю '+sym`);
change("lastMarketTime=serverTime;el('Status').textContent='';failures=0;", "lastMarketTime=serverTime;el('Status').textContent='';failures=0;retryAt=0;");
change("  if(job===ctrl&&active){\n   failures++;", `  if(job===ctrl&&Number.isInteger(e.http)&&e.http>=500&&e.http<=599){
   const wait=active?Math.min(80000,10000*2**(failures+1)):20000;
   retryAt=Math.max(retryAt,performance.now()+wait)
  }
  if(job===ctrl&&active){
   failures++;`);
change("if(active&&!document.hidden)timer=setTimeout(()=>load(requested,true),10000*2**failures)", `if(active&&!document.hidden){
    const remaining=retryAt-performance.now();
    timer=setTimeout(()=>load(requested,true),remaining>0?Math.ceil(remaining):10000*2**failures)
   }`);
// 418/429 with an unreadable/invalid Retry-After has no verified server deadline.
// Keep a distinct sticky record, never replace it with a finite guessed timeout.
// The shared guard applies to radar and graph requests in this candidate only.
change("let warning='',lastNotice='',fallback=false;", "let warning='',lastNotice='',fallback=false,unknown=false;const unknownKey=prefix+'unknown';");
change("     const db=localStorage;\n     for(let i=", "     const db=localStorage;\n     if(db.getItem(unknownKey)!==null)unknown=true;\n     for(let i=");
change("if(!key?.startsWith(prefix))continue;", "if(!key?.startsWith(prefix)||key===unknownKey)continue;");
change("   return now<cooldown;", "   return unknown||now<cooldown;");
change("   const until=Number.isSafeInteger(target)&&target<=8640000000000000?\n     Math.max(at+minimum,target):at+minimum;", `   const known=Number.isSafeInteger(target)&&target<=8640000000000000;
   const until=known?Math.max(at+minimum,target):at+minimum;
   if(!known){
    unknown=true;
    try{
     localStorage.setItem(unknownKey,JSON.stringify({at,http:response.status,reason:'retry-after-unreadable-or-invalid'}));
     if(localStorage.getItem(unknownKey)===null)throw Error();
    }catch{
     caution('Не сохранён запрет: срок сервера неизвестен. Не запускай рынок после перезагрузки или в другой вкладке.')
    }
   }`);
change("   lastNotice='Пауза до '+kyivExact(cooldown)+' по Киеву.';", `   lastNotice=unknown?'Срок ограничения Binance неизвестен: Retry-After недоступен или некорректен. Запросы остановлены до подтверждения разрешённого срока; локальный таймер не снимает запрет.':'Пауза до '+kyivExact(cooldown)+' по Киеву.';`);
// Parse only complete, unambiguous Retry-After values. Date.parse alone accepts arbitrary
// strings (e.g. "soon 5 GMT") and silently normalizes impossible dates and weekdays.
change("const requestPause=(()=>{",String.raw`function readRetryAfter(response){
 const at=Date.now(),raw=response.headers?.get('Retry-After');
 if(raw===null||raw===undefined)return {at,present:false,target:null};
 // HTTP field OWS is only SP / HTAB, not ECMAScript Unicode whitespace.
 const value=typeof raw==='string'?raw.replace(/^[ \t]+|[ \t]+$/g,''):'';
 if(/[^\x20-\x7E]/.test(value))return {at,present:true,target:null};
 let target=NaN;
 if(/^\d+$/.test(value)){
  const seconds=Number(value);
  if(Number.isSafeInteger(seconds)&&seconds>=0)target=at+seconds*1000
 }else if(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d{2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4} \d{2}:\d{2}:\d{2} GMT$/.test(value)){
  const date=Date.parse(value);
  if(Number.isSafeInteger(date)&&new Date(date).toUTCString()===value)target=date
 }
 return {at,present:true,target:Number.isSafeInteger(target)&&target>=0&&target<=8640000000000000?target:null}
}
const requestPause=(()=>{`);
change("fallback=false,unknown=false;const unknownKey", "fallback=false,unknown=false,monoUntil=0;const unknownKey");
change("if(![418,429].includes(http)||!Number.isSafeInteger(at)||at<=0||\n          !Number.isSafeInteger(until)||until<at+minimum", "if(![418,429,503].includes(http)||!Number.isSafeInteger(at)||at<=0||\n          !Number.isSafeInteger(until)||until<at+(http===503?0:minimum)");
change("return unknown||now<cooldown;", "return unknown||now<cooldown||performance.now()<monoUntil;");
change(String.raw`function remember(response){
   const at=Date.now(),value=response.headers?.get('Retry-After')?.trim()||'';
   const target=/^\d+(?:\.\d+)?$/.test(value)?at+Math.ceil(Number(value)*1000):
     value.endsWith('GMT')?Date.parse(value):NaN;
   const known=Number.isSafeInteger(target)&&target<=8640000000000000;
   const until=known?Math.max(at+minimum,target):at+minimum;`, `function remember(response,parsed=readRetryAfter(response)){
   const {at,target}=parsed,known=target!==null,floor=response.status===503?0:minimum;
   const until=known?Math.max(at+floor,target):at+floor;
   monoUntil=Math.max(monoUntil,performance.now()+Math.max(0,until-at));`);
change(":'Пауза до '+kyivExact(cooldown)+' по Киеву.';", ":Date.now()>=cooldown&&performance.now()<monoUntil?'Пауза по монотонным часам ещё '+Math.ceil((monoUntil-performance.now())/1000)+' с. Проверь часы устройства.':'Пауза до '+kyivExact(cooldown)+' по Киеву.';");
// Explicit, readable 503 deadline is also an origin guard for other consumers using get().
// An absent/unexposed 503 header cannot be distinguished; keep the bounded local policy.
// A visible but invalid value is an unresolved condition, not permission to retry in 20s.
change("   if(!r.ok)throw Object.assign(Error('Binance · HTTP '+r.status)",`   if(r.status===503){
    const parsed=readRetryAfter(r);
    if(parsed.present){
     requestPause.remember(r,parsed);
     if(parsed.target===null)throw Object.assign(Error(requestPause.notice()),{fatal:true,http:503,issue:'cooldown'});
     const retryAfterMs=Math.max(0,parsed.target-parsed.at);
     throw Object.assign(Error('Binance · HTTP 503 · видимый Retry-After '+Math.ceil(retryAfterMs/1000)+' с'),{http:503,retryAfterMs})
    }
   }
   if(!r.ok)throw Object.assign(Error('Binance · HTTP '+r.status)`);
change("retryAt=Math.max(retryAt,performance.now()+wait)", "retryAt=Math.max(retryAt,performance.now()+Math.max(wait,e.retryAfterMs??0))");
change("else note('Нет свежих данных · повтор через '+(10*2**failures)+' с','#ffc36c')", "else note('Нет свежих данных · повтор через '+Math.max(10*2**failures,Math.ceil((retryAt-performance.now())/1000))+' с','#ffc36c')");
change("remaining>0?Math.ceil(remaining):10000*2**failures", "remaining>0?Math.min(2147483647,Math.ceil(remaining)):10000*2**failures");
// A live sibling can receive a storage event before its next polling deadline.
change("function pauseFeed(){", `// Shared pause events are delivered only to sibling documents, not the writer.
if(typeof window!=='undefined')window.addEventListener('storage',e=>{
 if(!e.key?.startsWith('enot-radar-pause-v1:')||e.newValue===null||!requestPause.refresh())return;
 if(!active&&!job)return;
 stopFeed(rows.length?'Нет свежих данных · общая пауза · на экране сохранённый график':'Нет свежих данных · общая пауза');
 el('Status').textContent=requestPause.notice()
});
function pauseFeed(){`);
// A response can complete before its storage event is dispatched. Recheck at the commit boundary.
change("  if(job!==ctrl)return;\n  draft=active?openBar:null;", `  if(job!==ctrl)return;
  if(requestPause.refresh()){
   stopFeed(rows.length?'Нет свежих данных · общая пауза · на экране сохранённый график':'Нет свежих данных · общая пауза');
   el('Status').textContent=requestPause.notice();return
  }
  draft=active?openBar:null;`);
// Keep one immediate user replacement responsive; repeated in-flight cancellations
// open a short monotonic quiet window. Latest intent wins; no queue of network jobs.
change("history=false,lastMarketTime=null,retryAt=0;", "history=false,lastMarketTime=null,retryAt=0,lastCancel=-Infinity,quietUntil=0,queuedLoad=false;");
change("function stopFeed(message){\n clearDraft();\n clearTimeout(timer);\n if(job){job.abort();job=null}", `function cancelGraphJob(track=false){
 if(!job)return;
 if(track){
  const now=performance.now();
  if(now-lastCancel<1000)quietUntil=Math.max(quietUntil,now+1000);
  lastCancel=now
 }
 job.abort();job=null
}
function stopFeed(message,track=false){
 clearDraft();
 clearTimeout(timer);queuedLoad=false;
 cancelGraphJob(track)`);
change(" if(!active&&!job)return;\n stopFeed(rows.length?'Нет свежих данных", " if(!active&&!job&&!queuedLoad)return;\n stopFeed(rows.length?'Нет свежих данных");
change("if(active||job){stopFeed(rows.length?'Пауза · на экране сохранённый график':'Пауза · график не загружен');", "if(active||job||queuedLoad){stopFeed(rows.length?'Пауза · на экране сохранённый график':'Пауза · график не загружен',true);");
change(" if(!active)return;\n clearDraft();if(!document.hidden)", " if(!active){if(queuedLoad&&document.hidden)stopFeed('Пауза · вкладка скрыта');return}\n clearDraft();if(!document.hidden)");
change(" clearTimeout(timer);\n if(job){job.abort();job=null}\n el('Price')", " clearTimeout(timer);queuedLoad=false;\n cancelGraphJob(true);\n el('Price')");
change(" clearTimeout(timer);requested=period;", " clearTimeout(timer);queuedLoad=false;requested=period;");
change(" if(job)job.abort();job=null;\n if(!raw", " cancelGraphJob(true);\n if(!raw");
change("  el('Status').textContent='Загружаю '+sym", `  if(requestPause.refresh())throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});
  const quiet=quietUntil-performance.now();
  if(quiet>0){
   el('Status').textContent='Частая смена запроса · жду последний выбор.';
   note('Нет свежих данных · короткая пауза запросов','#ffc36c');
   queuedLoad=true;
   timer=setTimeout(()=>load(period,refresh),Math.ceil(quiet));
   return
  }
  el('Status').textContent='Загружаю '+sym`);
change("if(active&&!document.hidden){\n    const remaining=retryAt-performance.now();", "if(active&&!document.hidden&&!queuedLoad){\n    const remaining=retryAt-performance.now();");
// A storage event never fires in its own writer document. Notify the other local
// consumer synchronously after the common guard is established. Do not cancel
// the originator here: its own HTTP/backoff handler must retain its policy.
change(" return {refresh,remember,notice,show,expire};", ` let graphPause=()=>{};
 function notify(source,signal){
   if(!refresh())return;
   if(source==='graph')show();
   graphPause(source==='graph'?signal:null)
 }
 return {refresh,remember,notice,show,expire,notify,onGraphPause(fn){graphPause=fn}};
`);
change("async function get(path,signal){","async function get(path,signal,consumer='radar'){");
change("    requestPause.remember(r);","    requestPause.remember(r);requestPause.notify(consumer,signal);");
change("     requestPause.remember(r,parsed);","     requestPause.remember(r,parsed);requestPause.notify(consumer,signal);");
change("try{response=await get(path,signal)}","try{response=await get(path,signal,'graph')}");
change("// Shared pause events are delivered only to sibling documents, not the writer.", `// Same-document notification does not depend on persistence or storage-event delivery.
requestPause.onGraphPause(originSignal=>{
 // Only the current originating job retains its own error/backoff handling.
 if(originSignal&&job?.signal===originSignal)return;
 if(!active&&!job&&!queuedLoad)return;
 stopFeed(rows.length?'Нет свежих данных · общая пауза · на экране сохранённый график':'Нет свежих данных · общая пауза');
 el('Status').textContent=requestPause.notice()
});
// Shared pause events are delivered only to sibling documents, not the writer.`);
change("// Single in-flight request. Every manual selection invalidates the previous job.", "// Single logical intent; up to two dispatched graph transports until headers/settlement.");
// A graph selection invalidates its data immediately, but not the transport before
// headers. An already dispatched GET may have been counted by the server.
// Limit graph transports to two; keep only the latest intent. Radar unchanged.
change("async function get(path,signal,consumer='radar'){", `let graphReads=0,graphLateFailure=()=>{};
async function get(path,signal,consumer='radar'){`);
change(" const req=new AbortController(), abort=()=>req.abort(), t=setTimeout(abort,7000);\n signal.addEventListener('abort',abort,{once:true});\n try{\n   const r=await fetch('https://fapi.binance.com/fapi/v1/'+path,{cache:'no-store',credentials:'omit',signal:req.signal});", ` const graph=consumer==='graph';
 if(graph&&graphReads>=2)throw Error('График: два незавершённых запроса');
 const req=new AbortController(), abort=()=>req.abort(), t=setTimeout(abort,7000);
 if(graph)graphReads++;else signal.addEventListener('abort',abort,{once:true});
 try{
   let r;
   try{r=await fetch('https://fapi.binance.com/fapi/v1/'+path,{cache:'no-store',credentials:'omit',signal:req.signal})}
   catch(e){if(graph&&signal.aborted)graphLateFailure(null);throw e}
   // Once headers arrive, no obsolete body is needed. On HTTP refusal,
   // inspect the status before considering logical cancellation.
   if(graph&&(!r.ok||signal.aborted)){try{r.body?.cancel()?.catch(()=>{})}catch{}}
`);
change("     requestPause.remember(r,parsed);requestPause.notify(consumer,signal);\n     if(parsed.target===null)", "     requestPause.remember(r,parsed);requestPause.notify(consumer,signal);\n     if(graph&&signal.aborted&&!requestPause.refresh())graphLateFailure(503);\n     if(parsed.target===null)");
change("   if(!r.ok)throw Object.assign(Error('Binance · HTTP '+r.status),{fatal:[401,403,451].includes(r.status),http:r.status});\n   return await r.json();\n }finally{clearTimeout(t);signal.removeEventListener('abort',abort)}", `   if(!r.ok){
    if(graph&&signal.aborted)graphLateFailure(r.status);
    throw Object.assign(Error('Binance · HTTP '+r.status),{fatal:[401,403,451].includes(r.status),http:r.status})
   }
   if(graph){
    signal.throwIfAborted();
    signal.addEventListener('abort',abort,{once:true})
   }
   return await r.json();
 }finally{if(graph)graphReads--;clearTimeout(t);signal.removeEventListener('abort',abort)}`);
change("quietUntil=0,queuedLoad=false;", "quietUntil=0,queuedLoad=false,unresolvedGraphAccess=false;");
change("// Same-document notification does not depend on persistence or storage-event delivery.", `// Late unexposed 5xx is local backoff; an unknown/forbidden status
// is not permission to retry. The latter gate is sticky in this document.
graphLateFailure=http=>{
 const temporary=Number.isInteger(http)&&http>=500&&http<=599;
 if(temporary)retryAt=Math.max(retryAt,performance.now()+20000);
 else unresolvedGraphAccess=true;
 if(!active&&!job&&!queuedLoad)return; // archive/explicit pause stay intact
 stopFeed(rows.length?'Нет свежих данных · автообновление остановлено · сохранённый график':'Нет свежих данных · автообновление остановлено');
 el('Status').textContent=temporary?'Поздний отказ сервера · пауза не менее 20 с.':'Статус отменённого запроса неизвестен или доступ отклонён · повтор в этом документе остановлен.';
};
// Same-document notification does not depend on persistence or storage-event delivery.`);
change("  if(!history&&!refresh&&cache.has(id))return setView(sym,period,cache.get(id),'Снимок Binance');", `  if(!history&&!refresh&&cache.has(id)){
   setView(sym,period,cache.get(id),'Снимок Binance');
   note('Сохранённый снимок Binance · автообновление выключено');
   return
  }`);
change("  const remaining=retryAt-performance.now();\n  if(remaining>0)", `  if(unresolvedGraphAccess)throw Object.assign(Error('Статус отменённого запроса неизвестен или доступ отклонён. Запросы в этом документе остановлены. Проверь разрешённый доступ.'),{fatal:true,issue:'opaque'});
  const remaining=retryAt-performance.now();
  if(remaining>0)`);
change("  const quiet=quietUntil-performance.now();", "  const quiet=Math.max(quietUntil-performance.now(),graphReads>=2?100:0);");
change("el('Status').textContent='Частая смена запроса · жду последний выбор.';", "el('Status').textContent=graphReads>=2?'Жду завершения уже отправленных запросов · последний выбор.':'Частая смена запроса · жду последний выбор.';");
// K8: a read error cannot overwrite the warning that a server hold was not
// durably saved. Cold admission requires a successful read/write probe.
// Any storage fault in this document is sticky; do not infer recovery by reload.
change("const requestPause=(()=>{", `const radarHeaders=new Set();
let radarReads=0;
const radarHeadersPending=()=>[...radarHeaders].some(signal=>signal.signal.aborted);
const requestPause=(()=>{`);
change("let warning='',lastNotice='',fallback=false,unknown=false,monoUntil=0;const unknownKey=prefix+'unknown';", `let warning='',lastNotice='',fallback=false,unknown=false,monoUntil=0;
 let storageFault=false,storageChecked=false,criticalWarning='',radarUnknown=false;
 const unknownKey=prefix+'unknown';
 const probeKey='enot-radar-pause-probe-v1:'+Date.now()+':'+Math.random();
 function storageProblem(message){
   storageFault=true;
   criticalWarning=message+' Запросы рынка остановлены. Не запускай после перезагрузки или в другой вкладке, пока не подтверждён разрешённый срок и сохранность ограничений.';
   caution(criticalWarning)
 }
 function probeStorage(db){
   if(storageChecked)return;
   db.setItem(probeKey,'check');
   if(db.getItem(probeKey)!=='check')throw Error('pause storage readback');
   db.removeItem(probeKey);
   if(db.getItem(probeKey)!==null)throw Error('pause storage removal');
   storageChecked=true
 }`);
change("   warning=message;\n   set('pauseWarning',message);", "   warning=criticalWarning||message;\n   set('pauseWarning',warning);");
change("     const db=localStorage;\n     if(db.getItem(unknownKey)", "     const db=localStorage;\n     probeStorage(db);\n     if(db.getItem(unknownKey)");
change("     caution('Не удалось прочесть общую паузу. Сроки других вкладок могут быть недоступны.');", "     if(!storageFault)storageProblem('Не удалось прочесть или проверить запись общей паузы.');\n     else caution(criticalWarning);");
change("return unknown||now<cooldown||performance.now()<monoUntil;", "return storageFault||radarUnknown||radarHeadersPending()||unknown||now<cooldown||performance.now()<monoUntil;");
change("caution('Не сохранён запрет: срок сервера неизвестен. Не запускай рынок после перезагрузки или в другой вкладке.')", "storageProblem('Не сохранён запрет: срок сервера неизвестен.')");
change("caution('Пауза не сохранена. До указанного срока не запускай радар заново в другой вкладке или после перезагрузки.');", "storageProblem('Пауза не сохранена. '+(unknown?'Срок сервера неизвестен.':'До '+kyivExact(cooldown)+' по Киеву.'));");
change("lastNotice=unknown?'Срок ограничения Binance неизвестен: Retry-After недоступен или некорректен. Запросы остановлены до подтверждения разрешённого срока; локальный таймер не снимает запрет.':Date.now()>=cooldown&&performance.now()<monoUntil?'Пауза по монотонным часам ещё '+Math.ceil((monoUntil-performance.now())/1000)+' с. Проверь часы устройства.':'Пауза до '+kyivExact(cooldown)+' по Киеву.';", `lastNotice=unknown?'Срок ограничения Binance неизвестен: Retry-After недоступен или некорректен. Запросы остановлены до подтверждения разрешённого срока; локальный таймер не снимает запрет.':
    Date.now()<cooldown?'Пауза до '+kyivExact(cooldown)+' по Киеву.':
    performance.now()<monoUntil?'Пауза по монотонным часам ещё '+Math.ceil((monoUntil-performance.now())/1000)+' с. Проверь часы устройства.':
    storageFault?'Хранилище ограничений недоступно или не подтверждено. Рынок остановлен.':
    radarUnknown?'Статус отменённого запроса радара неизвестен или доступ отклонён. Рынок остановлен.':
    radarHeadersPending()?'Пауза · жду статусы уже отправленных запросов радара.':'Пауза до '+kyivExact(cooldown)+' по Киеву.';`);
change("if(source==='graph')show();","if(source==='graph'||!running)show();");
change("return {refresh,remember,notice,show,expire,notify,onGraphPause(fn){graphPause=fn}};", `function unresolvedRadar(){
   radarUnknown=true;
   notify('radar',null)
 }
 return {refresh,remember,notice,show,expire,notify,unresolvedRadar,onGraphPause(fn){graphPause=fn}};`);
// Retain the status of already-dispatched radar requests too. No more than the
// existing 14-worker pool across scans; an unresolved cancelled radar header
// gates both consumers, instead of allowing a short hold to mask a later 429.
change("if(requestPause.refresh())throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});\n const graph=consumer==='graph';", "if(requestPause.refresh()){requestPause.notify(consumer,signal);throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'})}\n const graph=consumer==='graph';");
change(" if(graph&&graphReads>=2)throw Error('График: два незавершённых запроса');", " if(graph&&graphReads>=2)throw Error('График: два незавершённых запроса');\n if(!graph&&radarReads>=14)throw Object.assign(Error('Радар: ожидаются ранее отправленные запросы'),{fatal:true,issue:'pending'});");
change(" if(graph)graphReads++;else signal.addEventListener('abort',abort,{once:true});", " const radarEntry={signal};\n if(graph)graphReads++;else {radarReads++;radarHeaders.add(radarEntry)}");
change("catch(e){if(graph&&signal.aborted)graphLateFailure(null);throw e}", "catch(e){if(!graph)radarHeaders.delete(radarEntry);if(signal.aborted){if(graph)graphLateFailure(null);else requestPause.unresolvedRadar()}throw e}\n   if(!graph)radarHeaders.delete(radarEntry);");
change("if(graph&&(!r.ok||signal.aborted))", "if(!r.ok||signal.aborted)");
change("if(graph&&signal.aborted)graphLateFailure(r.status);", "if(signal.aborted){if(graph)graphLateFailure(r.status);else if(r.status<500||r.status>=600)requestPause.unresolvedRadar()}");
change("   if(graph){\n    signal.throwIfAborted();\n    signal.addEventListener('abort',abort,{once:true})\n   }", "   signal.throwIfAborted();\n   signal.addEventListener('abort',abort,{once:true});");
change("}finally{if(graph)graphReads--;clearTimeout(t);signal.removeEventListener('abort',abort)}", "}finally{if(graph)graphReads--;else {radarReads--;radarHeaders.delete(radarEntry)}clearTimeout(t);signal.removeEventListener('abort',abort)}");

// Short shared holds must not open the gate while a graph transport dispatched
// before the refusal still has no observable status.
change("const radarHeaders=new Set();", "const radarHeaders=new Set(),graphHeaders=new Set();\nconst graphHeadersPending=()=>[...graphHeaders].some(entry=>entry.boundToPause);");
change("return storageFault||radarUnknown||radarHeadersPending()||unknown||now<cooldown||performance.now()<monoUntil;", `const held=storageFault||radarUnknown||unknown||now<cooldown||performance.now()<monoUntil;
 if(held)for(const entry of graphHeaders)entry.boundToPause=true;
 return held||radarHeadersPending()||graphHeadersPending();`);
change("radarHeadersPending()?'Пауза · жду статусы уже отправленных запросов радара.'", "(radarHeadersPending()||graphHeadersPending())?'Пауза · жду статусы уже отправленных запросов.'");
change("const radarEntry={signal};\n if(graph)graphReads++;else {radarReads++;radarHeaders.add(radarEntry)}", "const radarEntry={signal},graphEntry={signal,boundToPause:false};\n if(graph){graphReads++;graphHeaders.add(graphEntry)}else {radarReads++;radarHeaders.add(radarEntry)}");
change("catch(e){if(!graph)radarHeaders.delete(radarEntry);if(signal.aborted)", "catch(e){if(graph)graphHeaders.delete(graphEntry);else radarHeaders.delete(radarEntry);if(signal.aborted)");
change("if(!graph)radarHeaders.delete(radarEntry);\n   // Once headers", "if(graph)graphHeaders.delete(graphEntry);else radarHeaders.delete(radarEntry);\n   // Once headers");
change("}finally{if(graph)graphReads--;else {radarReads--;radarHeaders.delete(radarEntry)}", "}finally{if(graph){graphReads--;graphHeaders.delete(graphEntry)}else {radarReads--;radarHeaders.delete(radarEntry)}");

// K9: only update a status that still belongs to a shared-pause display.
// An explicit archive/cache or other local reason must not be overwritten.
change("queuedLoad=false,unresolvedGraphAccess=false;", "queuedLoad=false,unresolvedGraphAccess=false,graphSharedNotice=null;");
change("// Same-document notification does not depend on persistence or storage-event delivery.", `function showGraphSharedPause(){
 graphSharedNotice=requestPause.notice();
 el('Status').textContent=graphSharedNotice
}
function receiveGraphSharedPause(originSignal){
 // Only the current originating job retains its own error/backoff handling.
 if(originSignal&&job?.signal===originSignal)return;
 if(!active&&!job&&!queuedLoad){
  if(graphSharedNotice!==null&&el('Status').textContent===graphSharedNotice)showGraphSharedPause();
  return
 }
 stopFeed(rows.length?'Нет свежих данных · общая пауза · на экране сохранённый график':'Нет свежих данных · общая пауза');
 showGraphSharedPause()
}
// Same-document notification does not depend on persistence or storage-event delivery.`);
change(`requestPause.onGraphPause(originSignal=>{
 // Only the current originating job retains its own error/backoff handling.
 if(originSignal&&job?.signal===originSignal)return;
 if(!active&&!job&&!queuedLoad)return;
 stopFeed(rows.length?'Нет свежих данных · общая пауза · на экране сохранённый график':'Нет свежих данных · общая пауза');
 el('Status').textContent=requestPause.notice()
});`, "requestPause.onGraphPause(receiveGraphSharedPause);");
change(` if(!active&&!job&&!queuedLoad)return;
 stopFeed(rows.length?'Нет свежих данных · общая пауза · на экране сохранённый график':'Нет свежих данных · общая пауза');
 el('Status').textContent=requestPause.notice()
});`, " receiveGraphSharedPause(null)\n});");
change("   el('Status').textContent=requestPause.notice();return", "   showGraphSharedPause();return");
change(" el('Status').textContent='';\n try{\n  if(!history", " el('Status').textContent='';graphSharedNotice=null;\n try{\n  if(!history");
change("  if(job===ctrl&&Number.isInteger(e.http)", "  if(job===ctrl&&(e.issue==='cooldown'||[418,429].includes(e.http))&&requestPause.refresh())showGraphSharedPause();\n  if(job===ctrl&&Number.isInteger(e.http)");

// I: a normally cancelled radar transport is unresolved, NOT yet a refusal.
// Keep the graph's intent only while ALL cancelled radar header waits are
// independent of any observed shared hold. An actual hold remains fatal;
// never convert a short expired server hold into automatic resumption.
change("if(held)for(const entry of graphHeaders)entry.boundToPause=true;", `if(held){
  for(const entry of graphHeaders)entry.boundToPause=true;
  for(const entry of radarHeaders)entry.boundToPause=true;
 }`);
change("function remember(response,parsed=readRetryAfter(response)){", `function waitingRadarOnly(){
  const pending=[...radarHeaders].filter(entry=>entry.signal.aborted);
  return pending.length>0&&pending.every(entry=>!entry.boundToPause)&&
   !graphHeadersPending()&&!storageFault&&!radarUnknown&&!unknown&&
   Date.now()>=cooldown&&performance.now()>=monoUntil;
 }
 function remember(response,parsed=readRetryAfter(response)){`);
change("return {refresh,remember,notice,show,expire,notify,unresolvedRadar,onGraphPause(fn){graphPause=fn}};", "return {refresh,remember,notice,show,expire,notify,unresolvedRadar,waitingRadarOnly,onGraphPause(fn){graphPause=fn}};");
change("const radarEntry={signal},graphEntry={signal,boundToPause:false};", "const radarEntry={signal,boundToPause:false},graphEntry={signal,boundToPause:false};");
change("function receiveGraphSharedPause(originSignal){", `function deferGraphForRadar(){
 if(!active||!requestPause.waitingRadarOnly())return false;
 clearTimeout(timer);cancelGraphJob();clearDraft();
 el('Price').textContent='';
 showGraphSharedPause();
 note('Нет свежих данных · жду статусы радара, автообновление не выключено','#ffc36c');
 queuedLoad=true;
 if(!document.hidden)timer=setTimeout(()=>load(requested,true),100);
 return true;
}
function receiveGraphSharedPause(originSignal){`);
change("if(originSignal&&job?.signal===originSignal)return;", "if(originSignal&&job?.signal===originSignal)return;\n if(deferGraphForRadar())return;");
change("if(requestPause.refresh())throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});", `if(requestPause.refresh()){
   if(deferGraphForRadar())return;
   throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});
  }`);
change("if(requestPause.refresh()){\n   stopFeed(rows.length?", "if(requestPause.refresh()){\n   if(deferGraphForRadar())return;\n   stopFeed(rows.length?");
change("if(job===ctrl)clearDraft();if(job===ctrl)el('Status')", "if(job===ctrl&&e.issue==='cooldown'&&requestPause.refresh()&&deferGraphForRadar())return;\n  if(job===ctrl)clearDraft();if(job===ctrl)el('Status')");


change("if(graph&&signal.aborted&&!requestPause.refresh())graphLateFailure(503);", "if(graph&&signal.aborted&&!requestPause.refresh())graphLateFailure(503);\n     if(!graph&&signal.aborted&&parsed.target!==null&&parsed.target<=parsed.at)graphLateFailure(503);");
change("else if(r.status<500||r.status>=600)requestPause.unresolvedRadar()", "else if(r.status>=500&&r.status<=599)graphLateFailure(r.status);else requestPause.unresolvedRadar()");


// J: reconcile UI ownership and effective shared/local restriction. No new dispatch path.
change("warning=criticalWarning||message;","warning=criticalWarning?criticalWarning+' Текущий известный запрет: '+notice():message;");
change(" return held||radarHeadersPending()||graphHeadersPending();"," if(criticalWarning)caution(criticalWarning);\n return held||radarHeadersPending()||graphHeadersPending();");
change(" function remember(response,parsed=readRetryAfter(response)){"," function sharedOverrides(localRemaining){\n   return storageFault||radarUnknown||unknown||\n    ((radarHeadersPending()||graphHeadersPending())&&!waitingRadarOnly())||\n    Math.max(cooldown-Date.now(),monoUntil-performance.now())>Math.max(0,localRemaining);\n }\n function remember(response,parsed=readRetryAfter(response)){");
change("   }catch{\n     storageProblem('Пауза не сохранена. '+(unknown?'Срок сервера неизвестен.':'До '+kyivExact(cooldown)+' по Киеву.'));\n   }\n }","   }catch{\n     storageProblem('Пауза не сохранена. '+(unknown?'Срок сервера неизвестен.':'До '+kyivExact(cooldown)+' по Киеву.'));\n   }\n   if(criticalWarning)caution(criticalWarning);\n }");
change("   lastNotice=unknown?","   return unknown?");
change("(radarHeadersPending()||graphHeadersPending())?'Пауза · жду статусы уже отправленных запросов.':'Пауза до '+kyivExact(cooldown)+' по Киеву.';\n   return lastNotice;","(radarHeadersPending()||graphHeadersPending())?'Пауза · жду статусы уже отправленных запросов.':'Общая пауза завершена.';\n }\n function radarNotice(){\n   return lastNotice=notice();");
change("if(running)stop(notice(),'cooldown');\n   else set('msg',notice());","if(running)stop(radarNotice(),'cooldown');\n   else set('msg',radarNotice());");
change(" function expire(){\n   if(lastNotice&&Date.now()>=cooldown&&$('msg').textContent===lastNotice&&!refresh()){\n     set('msg','Пауза завершена. Радар можно запустить.');\n     lastNotice='';\n   }\n }"," function expire(){\n   if(lastNotice&&$('msg').textContent===lastNotice){\n     if(refresh())set('msg',radarNotice());\n     else{set('msg','Пауза завершена. Радар можно запустить.');lastNotice=''}\n   }\n   graphTick();\n }");
change("let graphPause=()=>{};","let graphPause=()=>{},graphTick=()=>{};");
change("return {refresh,remember,notice,show,expire,notify,unresolvedRadar,waitingRadarOnly,onGraphPause(fn){graphPause=fn}};","return {refresh,remember,notice,radarNotice,show,expire,notify,unresolvedRadar,waitingRadarOnly,sharedOverrides,onGraphPause(fn){graphPause=fn},onGraphTick(fn){graphTick=fn}};");
change("stop(requestPause.refresh()?requestPause.notice():e instanceof TypeError","stop(requestPause.refresh()?requestPause.radarNotice():e instanceof TypeError");
change("unresolvedGraphAccess=false,graphSharedNotice=null;","unresolvedGraphAccess=false,graphSharedNotice=null,graphLocalNotice=null;");
change(" el('Status').textContent=temporary?'Поздний отказ сервера · пауза не менее 20 с.':'Статус отменённого запроса неизвестен или доступ отклонён · повтор в этом документе остановлен.';"," showGraphLocal(temporary?'Поздний отказ сервера · пауза не менее 20 с.':graphOpaqueNotice);");
change("function showGraphSharedPause(){\n graphSharedNotice=requestPause.notice();\n el('Status').textContent=graphSharedNotice\n}","const graphOpaqueNotice='Статус отменённого запроса неизвестен или доступ отклонён · повтор в этом документе остановлен.';\nfunction showGraphLocal(message){\n graphSharedNotice=null;graphLocalNotice=message;el('Status').textContent=message\n}\nfunction ownsGraphStatus(){\n return (graphSharedNotice!==null&&el('Status').textContent===graphSharedNotice)||\n  (graphLocalNotice!==null&&el('Status').textContent===graphLocalNotice);\n}\nfunction showGraphSharedPause(){\n graphLocalNotice=null;graphSharedNotice=requestPause.notice();\n el('Status').textContent=graphSharedNotice\n}\nfunction graphRetryNotice(remaining){return 'Временный отказ сервера · до следующего запроса не менее '+Math.max(0,Math.ceil(remaining/1000))+' с.'}\nfunction reconcileGraphNotice(){\n if(graphSharedNotice===null||!ownsGraphStatus())return;\n if(requestPause.refresh()){showGraphSharedPause();return}\n if(active)return; // Only the existing scheduled path may resume active work.\n if(unresolvedGraphAccess)showGraphLocal(graphOpaqueNotice);\n else if(retryAt>performance.now())showGraphLocal(graphRetryNotice(retryAt-performance.now()));\n else{graphSharedNotice=null;graphLocalNotice=null;el('Status').textContent='Общая пауза завершена · график требует явного запуска.'}\n}");
change("if(graphSharedNotice!==null&&el('Status').textContent===graphSharedNotice)showGraphSharedPause();","if(ownsGraphStatus())showGraphSharedPause();");
change("requestPause.onGraphPause(receiveGraphSharedPause);","requestPause.onGraphPause(receiveGraphSharedPause);\nrequestPause.onGraphTick(reconcileGraphNotice);");
change("function pauseFeed(){\n if(active||job||queuedLoad)","function pauseFeed(){\n graphSharedNotice=null;graphLocalNotice=null;\n if(active||job||queuedLoad)");
change("el('Status').textContent='';graphSharedNotice=null;","el('Status').textContent='';graphSharedNotice=null;graphLocalNotice=null;");
change("  if(unresolvedGraphAccess)throw Object.assign(Error('Статус отменённого запроса неизвестен или доступ отклонён. Запросы в этом документе остановлены. Проверь разрешённый доступ.'),{fatal:true,issue:'opaque'});\n  const remaining=retryAt-performance.now();\n  if(remaining>0){\n   const seconds=Math.ceil(remaining/1000);\n   el('Status').textContent='Временный отказ сервера · до следующего запроса не менее '+seconds+' с.';","  const remaining=retryAt-performance.now();\n  const sharedHeld=requestPause.refresh();\n  if(sharedHeld&&requestPause.sharedOverrides(remaining))throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});\n  if(unresolvedGraphAccess)throw Object.assign(Error('Статус отменённого запроса неизвестен или доступ отклонён. Запросы в этом документе остановлены. Проверь разрешённый доступ.'),{fatal:true,issue:'opaque'});\n  if(remaining>0){\n   const seconds=Math.ceil(remaining/1000);\n   showGraphLocal(graphRetryNotice(remaining));");
change("  if(requestPause.refresh()){\n   if(deferGraphForRadar())return;\n   throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});","  if(sharedHeld){\n   if(deferGraphForRadar())return;\n   throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});");
change("   retryAt=Math.max(retryAt,performance.now()+Math.max(wait,e.retryAfterMs??0))\n  }\n  if(job===ctrl&&active){","   retryAt=Math.max(retryAt,performance.now()+Math.max(wait,e.retryAfterMs??0));\n   if(requestPause.refresh()&&requestPause.sharedOverrides(retryAt-performance.now())){\n    showGraphSharedPause();\n    if(active)stopFeed(rows.length?'Нет свежих данных · общая пауза · на экране сохранённый график':'Нет свежих данных · общая пауза');\n    return\n   }\n   if(graphSharedNotice===null)showGraphLocal(el('Status').textContent);\n  }\n  if(job===ctrl&&e.issue==='opaque'&&graphSharedNotice===null)showGraphLocal(el('Status').textContent);\n  if(job===ctrl&&active){");


// J: do not mistake a shorter external hold for the originating graph retry.
change("graphSharedNotice=null,graphLocalNotice=null;","graphSharedNotice=null,graphLocalNotice=null,graphLocalTimed=false,ownGraphHoldUntil=0;");
change("function showGraphLocal(message){\n graphSharedNotice=null;graphLocalNotice=message;el('Status').textContent=message","function showGraphLocal(message,timed=false){\n graphSharedNotice=null;graphLocalNotice=message;graphLocalTimed=timed;el('Status').textContent=message");
change(" graphLocalNotice=null;graphSharedNotice=requestPause.notice();\n el('Status').textContent=graphSharedNotice"," graphLocalNotice=null;graphLocalTimed=false;graphSharedNotice=requestPause.notice();\n const local=retryAt-performance.now();\n if(local>0&&!requestPause.sharedOverrides(local))graphSharedNotice+=' · '+graphRetryNotice(local);\n el('Status').textContent=graphSharedNotice");
change(" if(graphSharedNotice===null||!ownsGraphStatus())return;\n if(requestPause.refresh()){showGraphSharedPause();return}\n if(active)return;"," if(!ownsGraphStatus())return;\n if(graphSharedNotice===null){\n  if(!active&&graphLocalTimed){\n   if(requestPause.refresh()){showGraphSharedPause();return}\n   if(unresolvedGraphAccess)showGraphLocal(graphOpaqueNotice);\n   else if(retryAt>performance.now())showGraphLocal(graphRetryNotice(retryAt-performance.now()),true);\n   else showGraphLocal('Локальная пауза завершена · график требует явного запуска.');\n  }\n  return\n }\n if(requestPause.refresh()){showGraphSharedPause();return}\n if(active)return;");
change("else if(retryAt>performance.now())showGraphLocal(graphRetryNotice(retryAt-performance.now()));","else if(retryAt>performance.now())showGraphLocal(graphRetryNotice(retryAt-performance.now()),true);");
change(" if(originSignal&&job?.signal===originSignal)return;\n if(deferGraphForRadar())return;"," if(originSignal&&job?.signal===originSignal)return;\n if(deferGraphForRadar())return;\n ownGraphHoldUntil=0;");
change("if(sharedHeld&&requestPause.sharedOverrides(remaining))","if(sharedHeld&&requestPause.sharedOverrides(Math.min(remaining,ownGraphHoldUntil-performance.now())))");
change("showGraphLocal(graphRetryNotice(remaining));","showGraphLocal(graphRetryNotice(remaining),true);");
change("   if(requestPause.refresh()&&requestPause.sharedOverrides(retryAt-performance.now())){","   const own503=e.http===503&&Number.isFinite(e.retryAfterMs)&&e.retryAfterMs>0;\n   const held=requestPause.refresh();\n   ownGraphHoldUntil=own503&&held&&!requestPause.sharedOverrides(e.retryAfterMs)?performance.now()+e.retryAfterMs:0;\n   if(held&&requestPause.sharedOverrides(ownGraphHoldUntil-performance.now())){");
change("graphSharedNotice=null;graphLocalNotice=null;\n if(active||job||queuedLoad)","graphSharedNotice=null;graphLocalNotice=null;graphLocalTimed=false;\n if(active||job||queuedLoad)");
change("el('Status').textContent='';graphSharedNotice=null;graphLocalNotice=null;","el('Status').textContent='';graphSharedNotice=null;graphLocalNotice=null;graphLocalTimed=false;");


// K: preserve latest explicitly selected frame and bounded local recovery.
change("let graphReads=0,graphLateFailure=()=>{};","let graphReads=0,graphLateFailure=()=>{},radarLateTemporary=()=>{};");
change("if(!graph&&signal.aborted&&parsed.target!==null&&parsed.target<=parsed.at)graphLateFailure(503);","if(!graph&&signal.aborted&&parsed.target!==null&&parsed.target<=parsed.at)radarLateTemporary(radarEntry.boundToPause);");
change("else if(r.status>=500&&r.status<=599)graphLateFailure(r.status);else requestPause.unresolvedRadar()","else if(r.status>=500&&r.status<=599)radarLateTemporary(radarEntry.boundToPause);else requestPause.unresolvedRadar()");
change("const graphOpaqueNotice='Статус отменённого запроса неизвестен или доступ отклонён · повтор в этом документе остановлен.';","// A cancelled radar request with a *known temporary* status is still\n// not a healthy response. Extend only the graph's existing local lower bound.\n// Keep an already-active graph intent; never start stopped/one-shot/archive\n// or a transport that was bound to an observed actual shared prohibition.\nradarLateTemporary=bound=>{\n retryAt=Math.max(retryAt,performance.now()+20000);\n if(!active&&!job&&!queuedLoad)return;\n const held=requestPause.refresh();\n if(bound||unresolvedGraphAccess||(held&&!requestPause.waitingRadarOnly())){\n  stopFeed('Нет свежих данных · автообновление остановлено');\n  if(held&&!requestPause.waitingRadarOnly())showGraphSharedPause();\n  else if(unresolvedGraphAccess)showGraphLocal(graphOpaqueNotice);\n  else showGraphLocal(graphRetryNotice(retryAt-performance.now()),true);\n  return\n }\n if(!active){\n  stopFeed('Разовый снимок не выполнен · повтори вручную после локальной паузы');\n  showGraphLocal(graphRetryNotice(retryAt-performance.now()),true);return\n }\n clearTimeout(timer);queuedLoad=false;cancelGraphJob();clearDraft();el('Price').textContent='';\n const remaining=retryAt-performance.now();\n showGraphLocal(graphRetryNotice(remaining),true);\n note('Нет свежих данных · поздний временный отказ радара · повтор не ранее '+Math.ceil(remaining/1000)+' с','#ffc36c');\n if(!document.hidden)timer=setTimeout(()=>load(requested,true),Math.ceil(remaining));\n};\nconst graphOpaqueNotice='Статус отменённого запроса неизвестен или доступ отклонён · повтор в этом документе остановлен.';");
change(" if(active)return; // Only the existing scheduled path may resume active work."," if(active||queuedLoad)return; // Only a previously scheduled intent may resume work.");
change("function deferGraphForRadar(){\n if(!active||!requestPause.waitingRadarOnly())return false;","function deferGraphForRadar(){\n if((!active&&!job&&!queuedLoad)||!requestPause.waitingRadarOnly())return false;\n if(document.hidden&&!active){stopFeed('Разовый снимок отменён · вкладка скрыта');el('Status').textContent='';return true}");
change(" note('Нет свежих данных · жду статусы радара, автообновление не выключено','#ffc36c');\n queuedLoad=true;\n if(!document.hidden)timer=setTimeout(()=>load(requested,true),100);"," note(active?'Нет свежих данных · жду статусы радара, автообновление не выключено':'Разовый снимок · жду статусы радара, автообновление выключено','#ffc36c');\n queuedLoad=true;\n if(!document.hidden)timer=setTimeout(()=>load(requested,true),Math.max(100,Math.ceil(retryAt-performance.now())));");
change(" load(f,true)\n};\nel('Symbol').oninput"," load(requested,true)\n};\nel('Symbol').oninput");
change(" if(!active){if(queuedLoad&&document.hidden)stopFeed('Пауза · вкладка скрыта');return}"," if(!active){if((queuedLoad||job)&&document.hidden){stopFeed('Разовый снимок отменён · вкладка скрыта');graphSharedNotice=null;graphLocalNotice=null;graphLocalTimed=false;el('Status').textContent=''}return}");
change("'Пауза · ручной запрос пока отложен'","'Пауза · ручной запрос не выполнен; повтори после срока'");
change("el('Refresh').onclick=()=>load(f,true);\nel('Symbol').onkeydown=e=>{if(e.key==='Enter')load(f,true)};","el('Refresh').onclick=()=>load(requested,true);\nel('Symbol').onkeydown=e=>{if(e.key==='Enter')load(requested,true)};");
change(" setView('BTCUSDT',archive[f]?f:'15m',archive[f]||archive['15m'],'Архив TradingView')"," setView('BTCUSDT',archive[f]?f:'15m',archive[f]||archive['15m'],'Архив TradingView');requested=f");


// Offline archive is not a network intent, even when a radar header is late.
change("if((!active&&!job&&!queuedLoad)||!requestPause.waitingRadarOnly())return false;","if(history||(!active&&!job&&!queuedLoad)||!requestPause.waitingRadarOnly())return false;");
change("el('Status').textContent='В архиве нет данных для '+frames[period]+'. Включи рынок.';return}","el('Status').textContent='В архиве нет данных для '+frames[period]+'. Включи рынок.';job=null;return}");

// Terminal one-shot fault cannot leave a pending/wait label in the feed.
change("  if(job===ctrl)clearDraft();if(job===ctrl)el('Status')","  if(job===ctrl&&!active)note('Разовый снимок не выполнен · автообновление выключено','#ffc36c');\n  if(job===ctrl)clearDraft();if(job===ctrl)el('Status')");


// L: explicit provenance for a single observed originating graph 503.
// No comparison of wall-clock remainder with a freshly reconstructed monotonic
// deadline. Authorization preserves only an existing intent, never dispatches
// through the common guard. Any new actual restriction revokes that provenance.
change("let warning='',lastNotice='',fallback=false,unknown=false,monoUntil=0;","let warning='',lastNotice='',fallback=false,unknown=false,monoUntil=0,ownLease=null;");
change("storageFault=true;\n   criticalWarning=", "storageFault=true;ownLease=null;\n   criticalWarning=");
change("if(db.getItem(unknownKey)!==null)unknown=true;","if(db.getItem(unknownKey)!==null){unknown=true;ownLease=null}");
change("caution('Повреждена запись об ограничении. Проверь срок по последнему ответу.');","ownLease=null;caution('Повреждена запись об ограничении. Проверь срок по последнему ответу.');");
change("if(until<=now){if(clean)expired.push(key);continue}\n       if(at>now+90000)","if(until<=now){if(clean)expired.push(key);continue}\n       if(ownLease&&(ownLease.key!==key||ownLease.raw!==raw))ownLease=null;\n       if(at>now+90000)");
change("function remember(response,parsed=readRetryAfter(response)){\n   const {at,target}=parsed,known=target!==null,floor=response.status===503?0:minimum;\n   const until=known?Math.max(at+floor,target):at+floor;", `function knownRemaining(){return Math.max(0,cooldown-Date.now(),monoUntil-performance.now())}
 function ownOnly(lease){return !!lease&&lease===ownLease&&!storageFault&&!radarUnknown&&!unknown&&!graphHeadersPending()}
 function revokeOwn(){ownLease=null}
 function remember(response,parsed=readRetryAfter(response),originatingGraph=false){
   refresh();
   const {at,target}=parsed,known=target!==null,floor=response.status===503?0:minimum;
   const until=known?Math.max(at+floor,target):at+floor;
   const canOwn=originatingGraph&&response.status===503&&known&&target>at&&knownRemaining()===0&&!storageFault&&!radarUnknown&&!unknown&&!graphHeadersPending()&&(!radarHeadersPending()||waitingRadarOnly());
   ownLease=null;
   const key=prefix+until,raw=JSON.stringify({at,until,http:response.status});
   const candidate=canOwn?{key,raw}:null;`);
change("     const key=prefix+until,raw=JSON.stringify({at,until,http:response.status});\n     localStorage.setItem(key,raw);\n     if(localStorage.getItem(key)!==raw)throw Error();","     localStorage.setItem(key,raw);\n     if(localStorage.getItem(key)!==raw)throw Error();\n     ownLease=candidate;");
change("   if(criticalWarning)caution(criticalWarning);\n }\n function notice(){","   if(criticalWarning)caution(criticalWarning);\n   return ownLease;\n }\n function notice(){");
change("if(e.key?.startsWith(prefix)&&e.newValue!==null)show();","if(e.key?.startsWith(prefix)&&e.newValue!==null){revokeOwn();show()}");
change("radarUnknown=true;\n   notify('radar',null)","radarUnknown=true;ownLease=null;\n   notify('radar',null)");
change("waitingRadarOnly,sharedOverrides,onGraphPause","waitingRadarOnly,sharedOverrides,knownRemaining,ownOnly,revokeOwn,onGraphPause");
change("     requestPause.remember(r,parsed);requestPause.notify(consumer,signal);","     const ownLease=requestPause.remember(r,parsed,graph&&!signal.aborted);requestPause.notify(consumer,signal);");
change("{http:503,retryAfterMs})","{http:503,retryAfterMs,ownLease})");
change("graphLocalTimed=false,ownGraphHoldUntil=0;","graphLocalTimed=false,ownGraphHold=null;");
change(" active=false;failures=0;\n el('Auto')"," active=false;failures=0;ownGraphHold=null;\n el('Auto')");
change("if(local>0&&!requestPause.sharedOverrides(local))graphSharedNotice+=' · '+graphRetryNotice(local);","if(local>requestPause.knownRemaining())graphSharedNotice+=' · '+graphRetryNotice(local);");
change("if(history||(!active&&!job&&!queuedLoad)||!requestPause.waitingRadarOnly())return false;","if(history||(!active&&!job&&!queuedLoad)||(!requestPause.waitingRadarOnly()&&!(active&&requestPause.ownOnly(ownGraphHold))))return false;");
change(" if(originSignal&&job?.signal===originSignal)return;\n if(deferGraphForRadar())return;\n ownGraphHoldUntil=0;"," if(originSignal&&job?.signal===originSignal)return;\n if(active&&requestPause.ownOnly(ownGraphHold))return;\n if(deferGraphForRadar())return;\n ownGraphHold=null;");
change("function pauseFeed(){\n graphSharedNotice=null;graphLocalNotice=null;graphLocalTimed=false;\n if(active||job||queuedLoad){","function pauseFeed(){\n if(!active&&!job&&!queuedLoad){if(ownsGraphStatus())reconcileGraphNotice();return}\n graphSharedNotice=null;graphLocalNotice=null;graphLocalTimed=false;\n if(active||job||queuedLoad){");
change("if(sharedHeld&&requestPause.sharedOverrides(Math.min(remaining,ownGraphHoldUntil-performance.now())))","if(sharedHeld&&requestPause.sharedOverrides(0)&&!(active&&requestPause.ownOnly(ownGraphHold)))");
change("  const quiet=Math.max(quietUntil-performance.now(),graphReads>=2?100:0);","  ownGraphHold=null;\n  const quiet=Math.max(quietUntil-performance.now(),graphReads>=2?100:0);");
change("   const own503=e.http===503&&Number.isFinite(e.retryAfterMs)&&e.retryAfterMs>0;\n   const held=requestPause.refresh();\n   ownGraphHoldUntil=own503&&held&&!requestPause.sharedOverrides(e.retryAfterMs)?performance.now()+e.retryAfterMs:0;\n   if(held&&requestPause.sharedOverrides(ownGraphHoldUntil-performance.now())){","   const held=requestPause.refresh();\n   ownGraphHold=active&&requestPause.ownOnly(e.ownLease)?e.ownLease:null;\n   if(held&&requestPause.sharedOverrides(0)&&!ownGraphHold){");
change("   if(graphSharedNotice===null)showGraphLocal(el('Status').textContent);","   if(graphSharedNotice===null)showGraphLocal(graphRetryNotice(retryAt-performance.now()),true);");
change("showGraphLocal(temporary?'Поздний отказ сервера · пауза не менее 20 с.':graphOpaqueNotice);","showGraphLocal(temporary?graphRetryNotice(retryAt-performance.now()):graphOpaqueNotice,temporary);");


// M: a cancelled graph response with a known unbound 5xx has the same
// minimum local recovery policy as a cancelled radar response. Keep the
// latest *existing* intent, never revive stopped work or step past a guard.
change("if(graph&&signal.aborted&&!requestPause.refresh())graphLateFailure(503);","if(graph&&signal.aborted&&parsed.target!==null&&parsed.target<=parsed.at)graphLateFailure(503,graphEntry.boundToPause);");
change("if(signal.aborted){if(graph)graphLateFailure(r.status);","if(signal.aborted){if(graph)graphLateFailure(r.status,graphEntry.boundToPause);");
change(`graphLateFailure=http=>{
 const temporary=Number.isInteger(http)&&http>=500&&http<=599;
 if(temporary)retryAt=Math.max(retryAt,performance.now()+20000);
 else unresolvedGraphAccess=true;
 if(!active&&!job&&!queuedLoad)return; // archive/explicit pause stay intact
 stopFeed(rows.length?'Нет свежих данных · автообновление остановлено · сохранённый график':'Нет свежих данных · автообновление остановлено');
 showGraphLocal(temporary?graphRetryNotice(retryAt-performance.now()):graphOpaqueNotice,temporary);
};`,`graphLateFailure=(http,bound)=>{
 if(Number.isInteger(http)&&http>=500&&http<=599){radarLateTemporary(bound,'графика');return}
 unresolvedGraphAccess=true;
 if(!active&&!job&&!queuedLoad)return; // archive/explicit pause stay intact
 stopFeed(rows.length?'Нет свежих данных · автообновление остановлено · сохранённый график':'Нет свежих данных · автообновление остановлено');
 showGraphLocal(graphOpaqueNotice);
};`);
change("radarLateTemporary=bound=>{\n retryAt=Math.max(retryAt,performance.now()+20000);\n if(!active&&!job&&!queuedLoad)return;\n const held=requestPause.refresh();",`radarLateTemporary=(bound,source='радара')=>{
 retryAt=Math.max(retryAt,performance.now()+20000);
 if(history)return;
 const held=requestPause.refresh();
 if(!active&&!job&&!queuedLoad){
  // A previously completed *owned* local notice is no longer true. Do not
  // overwrite independent views or create a new request/timer.
  if(ownsGraphStatus()&&graphLocalNotice!==null&&!unresolvedGraphAccess){
   if(held&&!requestPause.waitingRadarOnly())showGraphSharedPause();
   else showGraphLocal(graphRetryNotice(retryAt-performance.now()),true)
  }
  return
 }`);
change("note('Нет свежих данных · поздний временный отказ радара · повтор не ранее '+Math.ceil(remaining/1000)+' с','#ffc36c');","note('Нет свежих данных · поздний временный отказ '+source+' · повтор не ранее '+Math.ceil(remaining/1000)+' с','#ffc36c');");


// N: distinguish an observed restriction bound to the exact originating
// graph lease from every external/unknown restriction. Keep transport
// admission unchanged: all bound headers still block dispatch.
change("if(until<=now){if(clean)expired.push(key);continue}\n       if(ownLease&&(ownLease.key!==key||ownLease.raw!==raw))ownLease=null;",`// At lease creation expired records were cleaned. A different valid
       // record observed later is evidence of another restriction even
       // if its shorter deadline has already passed (missed storage event).
       if(ownLease&&(ownLease.key!==key||ownLease.raw!==raw))ownLease=null;
       if(until<=now){if(clean)expired.push(key);continue}`);
change("  for(const entry of graphHeaders)entry.boundToPause=true;\n  for(const entry of radarHeaders)entry.boundToPause=true;",`  for(const entry of [...graphHeaders,...radarHeaders]){
   if(!entry.boundToPause)entry.ownBound=ownLease;
   else if(entry.ownBound!==ownLease)entry.ownBound=null;
   entry.boundToPause=true
  }`);
change("function ownOnly(lease){return !!lease&&lease===ownLease&&!storageFault&&!radarUnknown&&!unknown&&!graphHeadersPending()}",`function ownOnly(lease){return !!lease&&lease===ownLease&&!storageFault&&!radarUnknown&&!unknown&&
   [...graphHeaders,...radarHeaders].every(entry=>!entry.boundToPause||entry.ownBound===lease)}`);
change("function remember(response,parsed=readRetryAfter(response),originatingGraph=false){\n   refresh();", "function remember(response,parsed=readRetryAfter(response),originatingGraph=false){\n   refresh(true);");
change("   ownLease=null;\n   const key=prefix+until,raw=JSON.stringify({at,until,http:response.status});\n   const candidate=canOwn?{key,raw}:null;\n   monoUntil=",`   // RA0/expired 503 is local temporary information, not a new
   // actual shared prohibition or a reason to revoke a valid lease.
   if(response.status===503&&known&&target<=at)return null;
   ownLease=null;
   monoUntil=`);
change("   refresh(true);\n   if(until<=cooldown&&!warning)return;\n   cooldown=Math.max(cooldown,until);\n   try{\n     localStorage.setItem(key,raw);\n     if(localStorage.getItem(key)!==raw)throw Error();\n     ownLease=candidate;",`   cooldown=Math.max(cooldown,until);
   try{
     // Persist even a shorter actual restriction, so another document
     // can distinguish it from its own lease. Keep the legacy key and
     // mandatory fields. A nonce also distinguishes equal deadlines.
     const key=prefix+until,raw=JSON.stringify({at,until,http:response.status,id:Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')});
     localStorage.setItem(key,raw);
     if(localStorage.getItem(key)!==raw)throw Error();
     ownLease=canOwn&&!storageFault?{key,raw}:null;`);
change("   if(criticalWarning)caution(criticalWarning);\n   return ownLease;\n }\n function notice(){","   refresh(); // bind pending transports only after the read-back of provenance\n   if(criticalWarning)caution(criticalWarning);\n   return ownLease;\n }\n function notice(){");
change("graphLateFailure(503,graphEntry.boundToPause);","graphLateFailure(503,graphEntry.boundToPause,graphEntry.ownBound);");
change("graphLateFailure(r.status,graphEntry.boundToPause);","graphLateFailure(r.status,graphEntry.boundToPause,graphEntry.ownBound);");
change("if(!graph&&signal.aborted&&parsed.target!==null&&parsed.target<=parsed.at)radarLateTemporary(radarEntry.boundToPause);","if(!graph&&signal.aborted&&parsed.target!==null&&parsed.target<=parsed.at)radarLateTemporary(radarEntry.boundToPause,'радара',radarEntry.ownBound);");
// Two separately generated call sites; change asserts singular occurrence.
change("radarLateTemporary(radarEntry.boundToPause);else requestPause.unresolvedRadar()","radarLateTemporary(radarEntry.boundToPause,'радара',radarEntry.ownBound);else requestPause.unresolvedRadar()");
change("graphLateFailure=(http,bound)=>{\n if(Number.isInteger(http)&&http>=500&&http<=599){radarLateTemporary(bound,'графика');return}","graphLateFailure=(http,bound,ownBound)=>{\n if(Number.isInteger(http)&&http>=500&&http<=599){radarLateTemporary(bound,'графика',ownBound);return}");
change("radarLateTemporary=(bound,source='радара')=>{","radarLateTemporary=(bound,source='радара',ownBound=null)=>{");
change(" if(bound||unresolvedGraphAccess||(held&&!requestPause.waitingRadarOnly())){",` const mayPreserveOwn=active&&requestPause.ownOnly(ownGraphHold)&&(!bound||ownBound===ownGraphHold);
 if((bound&&!mayPreserveOwn)||unresolvedGraphAccess||(held&&!requestPause.waitingRadarOnly()&&!mayPreserveOwn)){`);
change("  if(sharedHeld&&requestPause.sharedOverrides(0)&&!(active&&requestPause.ownOnly(ownGraphHold)))",`  // If provenance was revoked by a shorter peer hold that has already
  // expired, the absence of a *current* guard is not permission to
  // automatically re-arm the earlier intent.
  if(ownGraphHold&&!requestPause.ownOnly(ownGraphHold)){
   stopFeed('Нет свежих данных · автообновление остановлено');
   if(sharedHeld)showGraphSharedPause();
   else showGraphLocal('Общая пауза завершена · график требует явного запуска.');
   return
  }
  if(sharedHeld&&requestPause.sharedOverrides(0)&&!(active&&requestPause.ownOnly(ownGraphHold)))`);
change("else{graphSharedNotice=null;graphLocalNotice=null;el('Status').textContent='Общая пауза завершена · график требует явного запуска.'}", "else{graphSharedNotice='Общая пауза завершена · график требует явного запуска.';graphLocalNotice=null;el('Status').textContent=graphSharedNotice}");


// A shorter peer deadline may be cleaned in that document before this
// document reads storage. Preserve only the latest observation identity,
// not another timestamp or independent permission to dispatch. The key is
// outside the legacy pause-record prefix, so older readers ignore it.
change(" const unknownKey=prefix+'unknown';"," const unknownKey=prefix+'unknown',observationKey='enot-radar-pause-observation-v1';");
change("     probeStorage(db);\n     if(db.getItem(unknownKey)", "     probeStorage(db);\n     if(ownLease&&db.getItem(observationKey)!==ownLease.id)ownLease=null;\n     if(db.getItem(unknownKey)");
change("     const key=prefix+until,raw=JSON.stringify({at,until,http:response.status,id:Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')});\n     localStorage.setItem(key,raw);\n     if(localStorage.getItem(key)!==raw)throw Error();\n     ownLease=canOwn&&!storageFault?{key,raw}:null;",`     const id=Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');
     const key=prefix+until,raw=JSON.stringify({at,until,http:response.status,id});
     localStorage.setItem(key,raw);
     if(localStorage.getItem(key)!==raw)throw Error();
     localStorage.setItem(observationKey,id);
     if(localStorage.getItem(observationKey)!==id)throw Error();
     ownLease=canOwn&&!storageFault?{key,raw,id}:null;`);


change(" showGraphLocal(graphRetryNotice(remaining),true);\n note('Нет свежих данных · поздний временный отказ '+source", " if(mayPreserveOwn&&held)showGraphSharedPause();\n else showGraphLocal(graphRetryNotice(remaining),true);\n note('Нет свежих данных · поздний временный отказ '+source");

// O: a late known temporary response invalidates any still-owned pause
// notice immediately, including a completed shared notice and a pending
// shared status just issued by RA0. Do not wait for the next UI tick.
change("if(ownsGraphStatus()&&graphLocalNotice!==null&&!unresolvedGraphAccess){","if(ownsGraphStatus()&&!unresolvedGraphAccess){");

// P: when an own-503 automatic wake misses its deadline materially, the
// page may see an old storage view before queued cross-document events.
// Do not infer fresh provenance from that read: stop the existing auto
// intent and require a new explicit action. This mitigation is not an
// atomic cross-document lock or a guarantee for on-time/manual requests.
change("const graphOpaqueNotice=", `function scheduleGraphWake(delay){
 const expected=performance.now()+delay;
 return setTimeout(()=>{
  if(active&&ownGraphHold&&performance.now()>=retryAt&&performance.now()-expected>=250){
   const held=requestPause.refresh();
   stopFeed('Нет свежих данных · таймер восстановления опоздал · нужен явный запуск');
   if(held)showGraphSharedPause();
   else showGraphLocal('Таймер восстановления опоздал · состояние соседних вкладок не подтверждено · график требует явного запуска.',true);
   return
  }
  return load(requested,true)
 },delay)
}
const graphOpaqueNotice=`);
change("timer=setTimeout(()=>load(requested,true),Math.ceil(remaining));","timer=scheduleGraphWake(Math.ceil(remaining));");
change("timer=setTimeout(()=>load(requested,true),Math.max(100,Math.ceil(retryAt-performance.now())));","timer=scheduleGraphWake(Math.max(100,Math.ceil(retryAt-performance.now())));");
change("timer=setTimeout(()=>load(requested,true),remaining>0?Math.min(2147483647,Math.ceil(remaining)):10000*2**failures)","timer=scheduleGraphWake(remaining>0?Math.min(2147483647,Math.ceil(remaining)):10000*2**failures)");
// Keep the completed local owner on the stopped notice's regular tick:
 // a peer storage record can become visible without a storage event.
change("else showGraphLocal('Локальная пауза завершена · график требует явного запуска.');","else showGraphLocal('Локальная пауза завершена · график требует явного запуска.',true);");


// Q: a positive, visible 503 recorded by this graph requires an independent
// asynchronous confirmation turn after its effective local/shared deadline.
// This marker is NOT a lease or permission, and survives pause/re-arm. The
// 500ms window mitigates observed delayed storage delivery, not atomicity.
change("graphLocalTimed=false,ownGraphHold=null;","graphLocalTimed=false,ownGraphHold=null,recoveryPending=false;");
change("async function load(period,refresh=false){","async function load(period,refresh=false,recoveryConfirmed=false){");
change("  if(active&&ownGraphHold&&performance.now()>=retryAt&&performance.now()-expected>=250){","  if((active||queuedLoad)&&recoveryPending&&performance.now()>=retryAt&&performance.now()-expected>=250){");
change("const graphOpaqueNotice=", `function waitRecoveryConfirmation(period,refresh){
 if(document.hidden){stopFeed('Разовый снимок отменён · вкладка скрыта');return}
 const delay=500,expected=performance.now()+delay;
 showGraphLocal('Проверка восстановления · новый запрос пока не отправлен.');
 note(active?'Нет свежих данных · проверяю завершение паузы':'Разовый снимок · проверяю завершение паузы','#ffc36c');
 queuedLoad=true;
 timer=setTimeout(()=>{
  if(!queuedLoad)return;
  if(performance.now()-expected>=250){
   const held=requestPause.refresh();
   stopFeed('Нет свежих данных · таймер подтверждения опоздал · нужен явный запуск');
   if(held)showGraphSharedPause();
   else showGraphLocal('Таймер подтверждения опоздал · график требует явного запуска.',true);
   return
  }
  return load(period,refresh,true)
 },delay);
}
const graphOpaqueNotice=`);
change("  ownGraphHold=null;\n  const quiet=", "  const quiet=");
change("  el('Status').textContent='Загружаю '+sym", "  if(recoveryPending&&!recoveryConfirmed){waitRecoveryConfirmation(period,refresh);return}\n  ownGraphHold=null;\n  el('Status').textContent='Загружаю '+sym");
change("   const held=requestPause.refresh();\n   ownGraphHold=active", "   if(e.http===503&&Number.isFinite(e.retryAfterMs)&&e.retryAfterMs>0)recoveryPending=true;\n   const held=requestPause.refresh();\n   ownGraphHold=active");
change("failures=0;retryAt=0;","failures=0;retryAt=0;recoveryPending=false;");

fs.writeFileSync(process.argv[3],html,{flag:'wx'});
