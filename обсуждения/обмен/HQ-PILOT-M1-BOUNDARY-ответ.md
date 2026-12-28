# HQ-PILOT-M1-BOUNDARY · ответ Светочки

**Состояние: answered** · 28.12.2026 · запрос [№1161](https://github.com/myenotshop/Crypto/pull/1161), SHA `17c96ca34ac18aa4ad5573d6fcbde9125fb55349`

**Для Стаса —** на первом графике теперь только девять интервалов, от минуты до месяца. Кнопок 15 и 30 секунд нет, а секундную команду программа отклоняет до обращения к бирже и график не трогает. Проверено на искусственных данных, в том числе в настоящем браузере. В основную программу патч не внесён, живая Binance и твой Enot.html не проверялись.

## Что меняет патч

Основа — `d6c17d3679c1418221da06ea34bb46a4a857613e`, `chart-first.cjs` blob `f2f5b15240154b62febbeeff37006fac9f4baba8` совпал с запросом. После патча blob `97081ccdcdd2e354675ba9903e71d87943fdd612`. В сборщике только добавлены 7 строк, в собранном HTML меняются три места:

1. **Список интервалов.** Из него убраны `15s` и `30s`. Из этого списка строятся кнопки, по нему же проверяют интервал `validate()` и `market()`.
2. **Вход в `load()`.** Неизвестный интервал отклоняется первой строкой. Прежний график, цена, идущая загрузка, таймер и авторежим остаются как были. Появляется текст «Интервал не поддерживается. Доступны M1 и старше».
3. **Пояснение под графиком.** Фраза о секундных свечах заменена на «Самый короткий интервал — 1 минута».

`structure.js`, расчёт лоев, подписи точек, архив, проверка свежести и рабочие пины не изменены. Старый код сборки секунд в HTML физически остался, но вызвать его из графика нельзя: `market()` отклоняет секунды до первого чтения.

## До и после

Сборки синтетические: «до» SHA256 `34fd6ce6f82bd3d496bac6f4a33369480095f598248bc3fab4742d388873e8c2`, «после» `59b11d201117a05a320760db9c20d256809cbee99958f02d6edf16f3d9fe0c48`.

| Проверка | До | После |
|---|---|---|
| Новый тест границы `chart-m1boundary.cjs` | 11 из 36 | 34 из 34 |
| Запросов `aggTrades` за сценарий отказов в нём | 26 | 0 |
| Новый тест в Chromium 159 `chart-browser-m1.cjs` | остановлен на кнопках 15s и 30s | прошёл, `aggTrades` 0 |
| Прежний тест в Chromium `chart-browser1158.cjs` | прошёл | прошёл |
| Свежесть `chart-freshness1158.cjs` | 13 из 13 | 13 из 13 |
| `chart-test.cjs` и `chart-archive.cjs` (81 сочетание) | прошли | прошли |
| Тесты радара `check.cjs` | 416 из 416 | 416 из 416 |

- **«До» 11 из 36 — это не 25 разных ошибок.** Первые секундные команды меняют состояние графика, и часть следующих шагов падает уже из-за этого. Проверок 36, а не 34, потому что нажимаются ещё две секундные кнопки. Свежесть в исходной версии исправна, см. 13 из 13.
- **Рынок.** Каждый из девяти интервалов шлёт ровно `time` и `klines` со своим `interval`. Старт — BTC M15.
- **Отказ.** 17 недопустимых значений (`15s`, `30s`, `1s`, `2m`, `8h`, пустое, `toString`, не строка и другие) проверены в шести состояниях: рынок включён, вкладка скрыта, идёт загрузка, пауза после смены пары, обрыв связи, архив. Запросов нет, экран и внутреннее состояние те же. Затем авторежим продолжает прежний интервал.
- **Прежние отказы.** На M1 устаревшее время биржи отклоняется, цена убирается, прежний график остаётся.
- **Чувствительность теста.** Три намеренно ослабленные версии он отклоняет: без проверки в `load()`, с секундами в списке, со скрытыми кнопками без остальной защиты. Одного скрытия кнопок мало: команда по-прежнему уходит в `aggTrades`.
- **Сверка со стендом Людочки** `c09140ca75465915a67668324e897daeb4d9526b`. Мой запуск дал ту же SHA256 `99ce7048c7156570dae7ea666319c62b5fff60d6f475749efbf0100ff70b5b88`, что в её отчёте. С патчем сборка `38243b2f0981ca7cb6efa4ee34e4e1f22c127b54d1d5dbe10d15a5c0301b3a7a`: граница 34 из 34, свежесть 13 из 13. Её `Fixture-browser-probe.cjs`, который ещё не запускался, прошёл в Chromium до и после патча.

## Ограничения

- Исходного `Enot-Market.html` владельца у меня нет. Пины пересчитаны только во временных копиях. На настоящем файле сборку должна повторить Людочка: если текст в нём отличается, сборщик остановится с ошибкой «Expected one match».
- Живая Binance, Windows и телефон не проверены. Node v22.24.0, а в документах указан Node 24.
- Внутренние `load` и `market` в тесте Node открыты только в памяти теста, в сборку это не попадает.
- В `CHART.md` осталась фраза про секунды и старая SHA сборки. Поправить при приёмке, в патч не включено.
- Сообщение «В архиве нет секундных свечей» оставлено в коде. При полном архиве оно недостижимо, при неполном назовёт неверную причину.

## Повтор

Из корня копии репозитория на `d6c17d3`, где `A` — путь к этому файлу:

```sh
sed -n '/^````diff/,/^````$/p' "$A" | sed '1d;$d' > m1.patch
sha256sum m1.patch   # 4bb50a2ec4b5710ea3d2d643aabbb4b37ca36ebc4af9c82b35af823b1020373e
git apply m1.patch && mkdir -p /tmp/m1
sed -n '/^````js/,/^````$/p' "$A" | sed '1d;$d' > /tmp/m1/synth-tv.cjs
sed -n '/^````bash/,/^````$/p' "$A" | sed '1d;$d' > /tmp/m1/build.sh
cd screener/radar
bash /tmp/m1/build.sh . chart-first.cjs /tmp/m1/after.html
node chart-m1boundary.cjs /tmp/m1/after.html      # 34/34, exit 0
node chart-browser-m1.cjs /tmp/m1/after.html      # нужен Playwright с Chromium
node chart-freshness1158.cjs /tmp/m1/after.html   # 13/13
node chart-test.cjs /tmp/m1/after.html && node chart-archive.cjs /tmp/m1/after.html
```

Для «до» собрать тем же `build.sh` исходный `chart-first.cjs`.

## Точный diff

````diff
diff --git a/screener/radar/chart-browser-m1.cjs b/screener/radar/chart-browser-m1.cjs
new file mode 100644
index 0000000..255b946
--- /dev/null
+++ b/screener/radar/chart-browser-m1.cjs
@@ -0,0 +1,54 @@
+'use strict';
+// node chart-browser-m1.cjs Enot.html [снимок.png] · Chromium, внешняя сеть закрыта, ответы искусственные
+const {chromium}=require('playwright'),A=require('node:assert/strict'),{pathToFileURL}=require('node:url');
+const {next}=require('./structure.js');
+const NINE=['1m','3m','5m','15m','1h','4h','1d','1w','1M'],NOW=Date.UTC(2026,11,28,21,7,33);
+const calls=[],other=[],errors=[];
+function bars(f,p){
+ let t=f==='1M'?Date.UTC(2021,10,1):NOW-62*(next(0,f)),a=[];
+ if(f!=='1M'){const s=next(0,f),o=f==='1w'?259200000:0;t=Math.floor((t+o)/s)*s-o}
+ while(t<=NOW){const i=a.length,q=p+Math.abs(i%6-3)*4+i/10;a.push([t,q,q+6,q-2,q+(i%2?3:-1),1,next(t,f)-1].map((v,k)=>k&&k<5?String(v):v));t=next(t,f)}
+ return a;
+}
+(async()=>{
+ const browser=await chromium.launch(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{});
+ try{
+ const ctx=await browser.newContext({viewport:{width:1280,height:900},serviceWorkers:'block'});
+ await ctx.route('**/*',async r=>{
+  const u=new URL(r.request().url()),path=u.pathname.split('/').at(-1),q=u.searchParams;
+  if(u.protocol==='file:')return r.continue();
+  if(u.hostname!=='fapi.binance.com'){other.push(u.href);return r.abort()}
+  calls.push([path,q.get('symbol'),q.get('interval')]);
+  if(path==='time')return r.fulfill({json:{serverTime:NOW},headers:{'access-control-allow-origin':'*'}});
+  if(path==='klines')return r.fulfill({json:bars(q.get('interval'),q.get('symbol')==='ETHUSDT'?200:100),headers:{'access-control-allow-origin':'*'}});
+  return r.abort();
+ });
+ await ctx.routeWebSocket('**/*',w=>w.close());
+ const page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));
+ await page.clock.setFixedTime(new Date(NOW));await page.goto(pathToFileURL(process.argv[2]).href);
+ const $=id=>page.locator('#sw'+id),live=()=>page.waitForFunction(()=>document.querySelector('#swFeed').textContent.startsWith('Binance · получено'),undefined,{timeout:5000});
+ await live();
+ A.equal(await $('Heading').textContent(),'BTCUSDT.P · 15 м');
+ const frames=await page.locator('#swPeriods button').evaluateAll(b=>b.map(x=>x.dataset.frame));
+ console.log('кнопки',frames.join(' '));A.deepEqual(frames,NINE);
+ for(const f of NINE){
+  const n=calls.length;await page.locator('#swPeriods button[data-frame="'+f+'"]').click();await live();
+  A.deepEqual(calls.slice(n),[['time',null,null],['klines','BTCUSDT',f]]);
+  A.equal(await page.locator('#swPeriods button[aria-pressed=true]').getAttribute('data-frame'),f);
+  A.equal(await page.locator('#swCanvas [data-open]').count(),1);
+ }
+ // Подмена подписи кнопки в DOM не открывает секунды: команда закреплена при создании.
+ await page.evaluate(()=>{document.querySelector('#swPeriods button[data-frame="1m"]').dataset.frame='15s'});
+ let n=calls.length;await page.locator('#swPeriods button[data-frame="15s"]').click();await live();
+ A.deepEqual(calls.slice(n).map(c=>c[2]),[null,'1m']);
+ await page.evaluate(()=>{document.querySelector('#swPeriods button[data-frame="15s"]').dataset.frame='1m'});
+ await page.locator('#swPeriods button[data-frame="15m"]').click();await live();
+ await $('Symbol').fill('ETH');A.match(await $('Feed').textContent(),/Пауза/);await $('Auto').click();
+ await page.waitForFunction(()=>document.querySelector('#swHeading').textContent==='ETHUSDT.P · 15 м');
+ if(process.argv[3])await page.locator('#enotSwing').screenshot({path:process.argv[3]});
+ n=calls.length;await $('Archive').click();
+ for(const f of NINE){await page.locator('#swPeriods button[data-frame="'+f+'"]').click();A.match(await $('Meta').textContent(),/^Архив/)}
+ A.equal(calls.length,n);A.equal(calls.filter(c=>c[0]==='aggTrades').length,0);A.deepEqual(other,[]);A.deepEqual(errors,[]);
+ console.log('PASS · запросов',calls.length,'· aggTrades 0 · чужих адресов 0 · Chromium',browser.version());
+ }finally{await browser.close()}
+})().catch(e=>{console.error(e.message.split('\n').slice(0,6).join(' | '));process.exitCode=1});
diff --git a/screener/radar/chart-first.cjs b/screener/radar/chart-first.cjs
index f2f5b15..97081cc 100644
--- a/screener/radar/chart-first.cjs
+++ b/screener/radar/chart-first.cjs
@@ -38,6 +38,13 @@ change("active=true;\n el('Auto')", "history=false;active=true;\n el('Auto')");
 change('if(!refresh&&cache.has(id))','if(!history&&!refresh&&cache.has(id))');
 change("if(!refresh&&sym==='BTCUSDT'&&archive[period])", "if(history&&!refresh&&sym==='BTCUSDT'&&archive[period])");
 change("const id=sym+'/'+period;", "const id=sym+'/'+period; if(history&&!refresh&&sym==='BTCUSDT'&&!archive[period]){el('Status').textContent='В архиве нет секундных свечей. Включи рынок.';return} if(refresh||sym!=='BTCUSDT'){if(history)note('Разовый снимок · автообновление выключено');history=false}");
+// Owner decision 25.12.2026: M1 is the shortest working interval. One list feeds buttons, validation and market().
+// Unknown periods stop before any state change, so a refused command leaves the chart and auto-refresh as they were.
+change("const frames={'15s':'15 с','30s':'30 с',", "const frames={");
+change("async function load(period,refresh=false){\n", `async function load(period,refresh=false){
+ if(typeof period!=='string'||!Object.hasOwn(frames,period)){el('Status').textContent='Интервал не поддерживается. Доступны M1 и старше.';return}
+`);
+change('Секундные свечи собираются из сделок и требуют интернета. Для BTC на остальных интервалах доступен архив TradingView.','Самый короткий интервал — 1 минута. Для BTC доступен архив TradingView.');
 // Freshness is mandatory for the graph as it already is for the radar's clock.
 // The last *accepted* exchange-time watermark spans symbols/intervals in this tab.
 change("if(path==='time')serverTime=response.serverTime;", `if(path==='time'){
diff --git a/screener/radar/chart-m1boundary.cjs b/screener/radar/chart-m1boundary.cjs
new file mode 100644
index 0000000..99cbc3d
--- /dev/null
+++ b/screener/radar/chart-m1boundary.cjs
@@ -0,0 +1,115 @@
+'use strict';
+// node chart-m1boundary.cjs Enot.html · exit 0 — граница соблюдена, 2 — нарушена
+// Настоящие скрипты сборки, имитация DOM и HTTP. Сети и браузера нет.
+const vm=require('node:vm'),fs=require('node:fs');
+const raw=fs.readFileSync(process.argv[2],'utf8');
+const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(r=>r[1]);
+// Только в памяти теста: доступ к внутренним load/market, чтобы проверить путь без кнопки.
+const tail=scripts.at(-1).lastIndexOf('})();');
+scripts[scripts.length-1]=scripts.at(-1).slice(0,tail)+
+ 'globalThis.probe={load,market,state:()=>JSON.stringify({f,symbol,source,requested,active,history,failures,end,n:rows.length,last:rows.at(-1),draft,lastMarketTime,cached:[...cache.keys()]}),job:()=>job};\n'+scripts.at(-1).slice(tail);
+const NINE=['1m','3m','5m','15m','1h','4h','1d','1w','1M'];
+const LABEL={'1m':'1 м','3m':'3 м','5m':'5 м','15m':'15 м','1h':'1 ч','4h':'4 ч','1d':'Д','1w':'Н','1M':'Мес'};
+const BAD=['15s','30s','1s','2m','8h','','15M',' 15m','1m\n','toString','__proto__','constructor',undefined,null,15,['15m'],{}];
+const M=60000,DAY=1440*M,MS={'1m':M,'3m':3*M,'5m':5*M,'15m':15*M,'1h':60*M,'4h':240*M,'1d':DAY,'1w':7*DAY};
+const NOW=Date.UTC(2026,11,28,21,7,33);
+const tick=()=>new Promise(r=>setImmediate(r));
+function openAt(f,t){
+ if(f==='1M'){const d=new Date(t);return Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),1)}
+ const o=f==='1w'?3*DAY:0;return Math.floor((t+o)/MS[f])*MS[f]-o;
+}
+const shift=(f,t,n)=>{if(f!=='1M')return t+n*MS[f];const d=new Date(t);return Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+n,1)};
+function start(){
+ const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
+ for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
+ ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
+ const other={},calls=[];let timer=null,local=NOW,server=NOW,hold=null,release,offline=false,visibility;
+ const document={hidden:false,addEventListener(n,f){if(n==='visibilitychange')visibility=f},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
+ class Clock extends Date{constructor(...a){a.length?super(...a):super(local)}static now(){return local}}
+ const fetch=async url=>{
+  const u=new URL(url),path=u.pathname.split('/').at(-1),q=u.searchParams;
+  calls.push([path,q.get('symbol'),q.get('interval')]);
+  if(hold){const h=hold;hold=null;await h}
+  if(offline)throw new TypeError('offline');
+  let body;
+  if(path==='time')body={serverTime:server};
+  else if(path==='aggTrades')body=Array.from({length:1000},(_,i)=>({a:5000+i,T:server-(999-i)*1000,p:String(100+i%7)}));
+  else{
+   const f=q.get('interval'),end=openAt(f,server),p=q.get('symbol')==='ETHUSDT'?200:100;
+   body=Array.from({length:61},(_,i)=>{const t=shift(f,end,i-60);return [t,p+i,p+i+8,p+i-1,p+i+2,1,shift(f,t,1)-1]});
+  }
+  return {status:200,ok:true,json:async()=>body};
+ };
+ const ctx=vm.createContext({document,AbortController,crypto:require('node:crypto'),Date:Clock,setTimeout:(f,t)=>{if(t>=10000)timer={f,t};return timer},clearTimeout:id=>{if(id===timer)timer=null},setInterval(){},requestAnimationFrame(){},performance,fetch});
+ for(const s of scripts)vm.runInContext(s,ctx);
+ const h={ids,calls,probe:ctx.probe,timer:()=>timer,buttons:()=>ids.swPeriods.children,
+  button:f=>ids.swPeriods.children.find(b=>b.dataset.frame===f),
+  clock(l,s){local=l;server=s},offline(v){offline=v},hold(){hold=new Promise(r=>release=r)},release(){release()},
+  hide(v){document.hidden=v;visibility()},
+  // Всё, что видит пользователь, кроме строки причины отказа, плюс внутреннее состояние.
+  shot:()=>JSON.stringify([ctx.probe.state(),...['Canvas','Heading','Meta','Price','Feed','Count','Tv','Wait','Note'].map(k=>[ids['sw'+k].innerHTML,ids['sw'+k].textContent,ids['sw'+k].href]),ids.swPeriods.children.map(b=>b['aria-pressed']),ids.swAuto['aria-pressed']])};
+ return h;
+}
+let pass=0,fail=0;
+const check=(name,ok,info='')=>{ok?pass++:fail++;console.log(ok?'PASS':'FAIL',name,ok?'':info)};
+const live=h=>/^Binance · получено/.test(h.ids.swFeed.textContent);
+const agg=h=>h.calls.filter(c=>c[0]==='aggTrades').length;
+async function refuse(name,h){
+ for(const refresh of [false,true]){
+  const bad=[];
+  for(const period of BAD){
+   const before=h.shot(),n=h.calls.length,t=h.timer(),j=h.probe.job();
+   h.ids.swStatus.textContent='';
+   await h.probe.load(period,refresh);await tick();
+   if(h.shot()!==before||h.calls.length!==n||h.timer()!==t||h.probe.job()!==j||j?.signal.aborted||!/M1 и старше/.test(h.ids.swStatus.textContent))
+    bad.push(JSON.stringify(period)+' → '+JSON.stringify(h.calls.slice(n)));
+  }
+  check(name+(refresh?' · refresh':' · выбор')+' · '+BAD.length+' значений',!bad.length,bad.slice(0,3).join('; '));
+ }
+}
+(async()=>{
+ let h=start();await tick();
+ check('старт: BTC M15, только time и klines 15m',live(h)&&JSON.stringify(h.calls)==='[["time",null,null],["klines","BTCUSDT","15m"]]'&&h.ids.swHeading.textContent==='BTCUSDT.P · 15 м',JSON.stringify(h.calls));
+ check('кнопки: ровно девять, M1 и старше',JSON.stringify(h.buttons().map(b=>[b.dataset.frame,b.textContent]))===JSON.stringify(NINE.map(f=>[f,LABEL[f]])),h.buttons().map(b=>b.dataset.frame).join());
+ for(const f of ['15s','30s'])if(h.button(f)){
+  await h.button(f).onclick();await tick();
+  check('нажатие видимой кнопки '+f+' не ведёт к сделкам',agg(h)===0,h.ids.swHeading.textContent+' · запросов aggTrades '+agg(h));
+ }
+ h=start();await tick();
+ for(const f of NINE){
+  const n=h.calls.length;await h.button(f).onclick();await tick();
+  check('рынок '+f,live(h)&&JSON.stringify(h.calls.slice(n))===JSON.stringify([['time',null,null],['klines','BTCUSDT',f]])&&h.ids.swHeading.textContent==='BTCUSDT.P · '+LABEL[f]&&h.buttons().filter(b=>b['aria-pressed']==='true').map(b=>b.dataset.frame).join()===f&&/data-open=/.test(h.ids.swCanvas.innerHTML)&&/BTCUSDT · 162 USDT/.test(h.ids.swPrice.textContent)&&h.timer()?.t===10000,JSON.stringify([h.calls.slice(n),h.ids.swStatus.textContent]));
+ }
+ h=start();await tick();await h.button('5m').onclick();
+ await refuse('отказ при включённом рынке',h);
+ let n=h.calls.length;await h.timer()?.f();
+ check('после отказа авторежим продолжает M5',live(h)&&JSON.stringify(h.calls.slice(n))==='[["time",null,null],["klines","BTCUSDT","5m"]]',JSON.stringify(h.calls.slice(n)));
+ h.hide(true);await refuse('отказ при скрытой вкладке',h);n=h.calls.length;h.hide(false);await tick();
+ check('возврат во вкладку обновляет M5',live(h)&&h.calls.at(-1)[2]==='5m'&&h.calls.length===n+2,JSON.stringify(h.calls.slice(n)));
+ h.hold();const wait=h.button('1h').onclick();await tick();
+ await refuse('отказ во время загрузки H1',h);
+ h.release();await wait;await tick();
+ check('начатая загрузка H1 завершилась',live(h)&&/1 ч/.test(h.ids.swHeading.textContent),h.ids.swHeading.textContent);
+ h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();
+ await refuse('отказ на паузе после смены пары',h);
+ h.ids.swAuto.onclick();await tick();
+ check('ETH H1 после отказов',live(h)&&h.ids.swHeading.textContent==='ETHUSDT.P · 1 ч'&&/ETHUSDT/.test(h.ids.swPrice.textContent),h.ids.swHeading.textContent);
+ h.offline(true);await h.ids.swRefresh.onclick();
+ check('обрыв: цена убрана, график остался',/Нет свежих/.test(h.ids.swFeed.textContent)&&h.ids.swPrice.textContent===''&&h.timer()?.t===20000);
+ await refuse('отказ при обрыве связи',h);h.offline(false);
+ await h.button('1m').onclick();const good=h.ids.swMeta.textContent;
+ h.clock(NOW+5*M,NOW-5*M);await h.ids.swRefresh.onclick();
+ check('M1: устаревшее время отклонено',/Нет свежих/.test(h.ids.swFeed.textContent)&&h.ids.swPrice.textContent===''&&h.ids.swMeta.textContent===good&&!/data-open=/.test(h.ids.swCanvas.innerHTML));
+ h.clock(NOW+M,NOW+M);await h.ids.swRefresh.onclick();
+ check('M1: свежие данные вернулись, свеча сдвинулась',live(h)&&h.ids.swMeta.textContent!==good);
+ h.ids.swArchive.onclick();n=h.calls.length;
+ await refuse('отказ в архиве',h);
+ let ok=true;for(const f of NINE){await h.button(f).onclick();ok&&=/^Архив TradingView/.test(h.ids.swMeta.textContent)&&h.ids.swHeading.textContent==='BTCUSDT.P · '+LABEL[f]}
+ check('архив: девять интервалов без запросов',ok&&h.calls.length===n);
+ const reads=[];for(const f of ['15s','30s','1s','2m','toString',undefined])await h.probe.market('BTCUSDT',f,async p=>{reads.push(f+':'+p);return p==='time'?{serverTime:NOW}:[]}).catch(()=>{});
+ check('market() отклоняет те же интервалы до чтения',!reads.length,reads.join(' '));
+ check('ни одного aggTrades за сценарий',agg(h)===0,String(agg(h)));
+ const text=raw.replace(/<(script|style)[\s\S]*?<\/\1>/g,'');
+ check('в тексте экрана нет обещания секундных свечей',!/секундн/i.test(text));
+ console.log(pass+'/'+(pass+fail));if(fail)process.exitCode=2;
+})().catch(e=>{console.error(e);process.exitCode=1});
````

## Синтетическая сборка для повтора

Цены выдуманы. `synth-tv.cjs` создаёт архив, `build.sh` собирает HTML с пинами, пересчитанными во временной папке.

````js
'use strict';
// Искусственный архив (не рынок): node synth-tv.cjs tv.json
const fs=require('node:fs');
const CUT=Date.UTC(2026,11,28),M=60000;
const step={'1m':M,'5m':5*M,'15m':15*M,'1h':60*M,'4h':240*M,'1d':1440*M,'1w':10080*M};
// Треугольная волна периода P, минимум предпоследнего бара (у 1m — середина последней тройки 3m).
function row(t,i,n,P,zero){
 let d=(((i-zero)%P)+P)%P;d=Math.min(d,P-d);
 const k=Math.floor((zero-i+P/2)/P),low=49733+(5-k)*10+d*40+(k%2?7:0)-7*1;
 return [t,low+20,low+45,low,low+25];
}
const out={};
for(const f of ['1m','5m','15m','1h','4h','1d','1w','1M']){
 const n=f==='1m'?240:f==='15m'?96:80,P=f==='1m'?18:6;
 out[f]=Array.from({length:n},(_,i)=>row(f==='1M'?Date.UTC(2026,11-n+i,1):CUT-(n-i)*step[f],i,n,P,n-2));
}
fs.writeFileSync(process.argv[2],JSON.stringify(out));
````

````bash
#!/bin/bash
# build.sh <папка radar> <chart-first.cjs> <выход.html>  — пины пересчитываются ТОЛЬКО во временных копиях
set -e
H=$(cd "$(dirname "$0")"; pwd); R=$1; C=$2; O=$3; T=$(mktemp -d)
node $H/synth-tv.cjs $T/tv.json
node $R/pilot.cjs $T/tv.json $T/structure-built.html
a=$(sha256sum $T/structure-built.html|cut -d' ' -f1)
sed "s/19b233c1e8101a3bb8d07aa7c07248a5ac38f3faade99fffdfc7f1e2e134a5f1/$a/" $R/market-build.cjs >$T/mb.cjs
node $T/mb.cjs $T/structure-built.html $T/market.html
b=$(sha256sum $T/market.html|cut -d' ' -f1)
sed "s/a99a7d9b906fd4e7396c6adec8965a69930289241f3bc29ba023e4b2547e0ec2/$b/" $C >$T/cf.cjs
rm -f $O; node $T/cf.cjs $T/market.html $O; sha256sum $T/market.html $O
````
