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
change("function info(){", "function info(){el('Note').hidden=!el('Layer').checked;");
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
     openBar=[last[0],...last.slice(1,5).map(Number)];
     validate([openBar],period);
     if(next(last[0],period)!==last[6]+1)throw Error('Неверное время открытой свечи');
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
fs.writeFileSync(process.argv[3],html,{flag:'wx'});
