# HQ-PILOT-PUBLIC-CHANNEL · ответ Светочки

**Состояние: blocked** · 28.12.2026 · запрос [№1169](https://github.com/myenotshop/Crypto/pull/1169), SHA `bcea825b268bbde64b2c24c61f08f1aec9039d18` · график `1ca936ac0c2bfeb8553d19d2a2a206274c335425`

**Для Стаса —** живой график из моего облака проверить нельзя: Binance ответила отказом HTTP 451 на первый же запрос, и я остановилась. Рыночных данных не получено ни одной свечи. Экран при отказе повёл себя честно: цены нет, написано «Нет свежих данных». Как график загрузится на твоём компьютере, это не показывает.

## Реальный канал

Один прогон в Chromium 159.0.8154.112 на Linux, страница открыта как локальный файл. Страница сама отправила первый запрос.

| Что | Факт |
|---|---|
| Время | 28.12.2026, запрос 21:56:44 UTC, ответ 21:56:45 UTC |
| Источник | Binance Futures USD-M, `GET https://fapi.binance.com/fapi/v1/time` |
| Ответ | HTTP 451, отвечает CloudFront |
| CORS | в ответе нет `Access-Control-Allow-Origin`, браузер скрыл ответ от страницы (`MissingAllowOriginHeader`) |
| Отправлено | 1 GET из 8 разрешённых |
| Свечи BTC M15, BTC M1, ETH | не запрашивались: проверка остановлена на первом отказе |
| Последняя закрытая свеча, черновик | данных нет |

Прогон шёл через штатный выход в сеть облачной среды. Регион, CORS и сетевые правила не обходились, другие адреса не пробовались. Код 451 совпадает с прежней записью в [README обмена](README.md).

**Экран сразу после отказа:** «Нет свежих данных · повтор через 20 с», «BTCUSDT · 15 м не загружено. Проверь доступ к Binance.» Цены, свечей и открытой свечи нет, архив вместо рынка не подставлен.

## Что нашлось

1. **Страница не узнаёт про 451.** В коде 451 должен сразу останавливать обновление. Но настоящий отказ пришёл без CORS-заголовка, поэтому страница видит обычный сбой сети и повторяет запрос.
2. **Неточная надпись на пустом экране.** После отказа я нажала «Пауза», появилось «Пауза · на экране сохранённый график», хотя ни одной свечи не загружалось. Код пишет эту фразу всегда.

Код я не меняла.

## Локальный тест отказа · искусственные данные, не рынок

Локальный сервер на `127.0.0.1`, правило CORS применяет сам Chromium, часы страницы ускорены.

| Случай | Запросов с отказом, время от первого | Итог на экране |
|---|---|---|
| 451 без CORS-заголовка, со старта | 4: через 0, 20, 60 и 140 с | потом «автообновление остановлено», графика и цены нет |
| 451 с CORS-заголовком, со старта | 1 | остановлено сразу, виден «HTTP 451» |
| Был график, затем 451 без заголовка | 4: через 0, 20, 60 и 140 с | прежний график остался с пометкой, цена и открытая свеча убраны |
| Был график, затем 451 с заголовком | 1 | то же, остановлено сразу |

В первых двух случаях после возврата канала кнопка «Включить рынок» загрузила искусственный график. То есть повторы конечны, старые данные за свежие не выдаются.

Подмена ответа через `route.fulfill` в Playwright этого различия не показала: оба варианта 451 дошли до страницы как читаемые. Для проверки CORS нужен настоящий сервер.

## Что осталось открытым

- **Критерий живого канала не выполнен.** Нужен запуск там, где Binance доступна обычным путём, например в обычном браузере Стаса на его сборке. Успех: строка «Binance · получено на … UTC» с текущим временем, цена, последняя закрытая свеча M15 и пунктирная открытая. Затем то же для M1 и ETH.
- **Отказы 418 и 429 не проверены.** Если Binance присылает их тоже без CORS-заголовка, страница не прочитает срок паузы. Это предположение. Специально вызывать такие отказы нельзя.
- Windows и телефон не проверены. Сборка синтетическая, исходного `Enot-Market.html` у меня нет. Node v22.24.0, в CHART.md указан 24. Остаток квоты из облака мне не виден. Зачётом Л1 это не является.

## Повтор

Стенд из `screener/radar` на указанном SHA: `node chart-fixture1160.cjs . /новая/папка`. SHA-256 `Enot-SYNTHETIC.html` — `cacb7b73c5bdd18a5afb2bc9c315a411d76a22fe1d7c5c083ef4d74238c6ea39`, совпал с CHART.md. Сеть в стенде включает флаг `__ENOT_TEST_FIXTURE__`.

- `live.cjs` пропускает только `time` и `klines` BTC/ETH на 15m/1m с `limit=151`, считает GET, WebSocket закрывает. При успехе он загрузит только BTC M15 и нажмёт «Пауза», M1 и ETH в нём не дописаны.
- `server.cjs` — локальный тест из таблицы выше, в интернет не ходит.

<details><summary>live.cjs</summary>

```js
'use strict';
// node live.cjs Enot.html out-prefix  · реальная сеть, не более 8 GET, остановка на первом отказе
const {chromium}=require('playwright'),{pathToFileURL}=require('node:url');
const MAX=8,sent=[],blocked=[],log=[],errors=[];let stop=false;
const ok=u=>u.origin==='https://fapi.binance.com'&&(u.pathname==='/fapi/v1/time'&&!u.search||u.pathname==='/fapi/v1/klines'&&/^\?symbol=(BTC|ETH)USDT&interval=(15m|1m)&limit=151$/.test(u.search));
(async()=>{
 const b=await chromium.launch();
 try{
  const ctx=await b.newContext({viewport:{width:1280,height:1000},serviceWorkers:'block'});
  await ctx.addInitScript(()=>{window.__ENOT_TEST_FIXTURE__=true});
  await ctx.route('**/*',async r=>{
   const q=r.request(),u=new URL(q.url());
   if(u.protocol==='file:'||u.protocol==='data:'||u.protocol==='blob:')return r.continue();
   if(stop||q.method()!=='GET'||!ok(u)||sent.length>=MAX){blocked.push(u.pathname+u.search);return r.abort()}
   sent.push({t:new Date().toISOString(),url:u.pathname+u.search});return r.continue();
  });
  await ctx.routeWebSocket('**/*',w=>{blocked.push('ws');w.close()});
  const page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));
  page.on('console',m=>m.type()==='error'&&log.push({console:m.text().slice(0,400)}));
  const cdp=await ctx.newCDPSession(page);await cdp.send('Network.enable');
  const urls={};
  cdp.on('Network.requestWillBeSent',e=>urls[e.requestId]=e.request.url);
  const pick=h=>Object.fromEntries(Object.entries(h).filter(([k])=>/^(access-control|content-type|date|server|retry-after|x-mbx|via|x-cache)/i.test(k)));
  cdp.on('Network.responseReceivedExtraInfo',e=>{if((urls[e.requestId]||'').startsWith('http')){log.push({raw:urls[e.requestId],status:e.statusCode,h:pick(e.headers)});if(e.statusCode!==200)stop=true}});
  cdp.on('Network.loadingFailed',e=>{if((urls[e.requestId]||'').startsWith('http')){log.push({failed:urls[e.requestId],err:e.errorText,cors:e.corsErrorStatus,blocked:e.blockedReason});stop=true}});
  page.on('response',async r=>{const u=new URL(r.url());if(u.protocol!=='https:')return;const x={resp:u.pathname+u.search,status:r.status()};try{const t=await r.text();if(r.status()!==200)x.body=t.slice(0,300);else if(u.pathname.endsWith('time'))x.serverTime=JSON.parse(t).serverTime,x.local=Date.now();else{const a=JSON.parse(t),n=a.length;x.n=n;x.last=a.slice(-2)}}catch(e){x.bodyErr=e.message.slice(0,100)}log.push(x)});
  const $=id=>page.locator('#sw'+id);
  const ui=async k=>{const o={k,at:new Date().toISOString()};for(const i of ['Heading','Meta','Feed','Price','Status','Auto'])o[i]=await $(i).innerText();o.open=await page.locator('[data-open]').count();return o};
  const settle=()=>page.waitForFunction(()=>!document.querySelector('#swFeed').textContent.startsWith('Проверяю'),undefined,{timeout:25000});
  const states=[];
  await page.goto(pathToFileURL(process.argv[2]).href);
  await settle();states.push(await ui('BTC 15m'));
  await page.locator('#enotSwing').screenshot({path:process.argv[3]+'-1.png'});
  if(!stop&&states[0].Feed.startsWith('Binance · получено')){
   await $('Auto').click();states.push(await ui('пауза'));
  }
  await page.waitForTimeout(500);
  if(await $('Auto').innerText()==='Пауза')await $('Auto').click();
  states.push(await ui('после остановки'));
  console.log(JSON.stringify({chromium:b.version(),sent,blocked,log,errors,states},null,1));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
```

</details>

<details><summary>server.cjs</summary>

```js
'use strict';
// node server.cjs Enot-SYNTHETIC.html · копия с адресом 127.0.0.1, все ответы искусственные, CORS применяет Chromium
const {chromium}=require('playwright'),{pathToFileURL}=require('node:url'),http=require('node:http'),fs=require('node:fs'),path=require('node:path');
const M=900000,T0=Date.UTC(2026,11,28,20)+3000,B='https://fapi.binance.com/fapi/v1/';
(async()=>{
 let good,cors,n,at,now,ok;
 const srv=http.createServer((q,r)=>{const u=new URL(q.url,'http://x');
  if(good){ok++;const c=Math.floor(now/M)*M;r.writeHead(200,{'content-type':'application/json','access-control-allow-origin':'*'});
   return r.end(JSON.stringify(u.pathname.endsWith('time')?{serverTime:now}:Array.from({length:151},(_,i)=>{const t=c-(150-i)*M,l=100+i*7%13;return [t,String(l+1),String(l+3),String(l),String(l+2),'1',t+M-1]})))}
  n++;at.push(Math.round((now-T0)/1000));r.writeHead(451,{'content-type':'application/json',...(cors?{'access-control-allow-origin':'*'}:{})});r.end('{"msg":"SYNTHETIC"}')});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const html=fs.readFileSync(process.argv[2],'utf8');if(html.split(B).length!==2)throw Error('one match expected');
 const copy=path.join(path.dirname(process.argv[2]),'Enot-LOCAL.html');fs.writeFileSync(copy,html.replace(B,'http://127.0.0.1:'+srv.address().port+'/fapi/v1/'));
 const b=await chromium.launch();
 try{for(const [name,c,first] of [['451 без ACAO, со старта',false,false],['451 с ACAO, со старта',true,false],['успех, затем 451 без ACAO',false,true],['успех, затем 451 с ACAO',true,true]]){
  good=first;cors=c;n=0;ok=0;at=[];now=T0;const other=[];
  const ctx=await b.newContext({viewport:{width:1280,height:1000},serviceWorkers:'block'});
  await ctx.addInitScript(()=>{window.__ENOT_TEST_FIXTURE__=true});await ctx.routeWebSocket('**/*',w=>w.close());
  await ctx.route(u=>u.protocol!=='file:'&&u.hostname!=='127.0.0.1',r=>{other.push(r.request().url());return r.abort()});
  const page=await ctx.newPage();await page.clock.install({time:new Date(T0)});await page.clock.pauseAt(new Date(T0+1000));now=T0+1000;
  await page.goto(pathToFileURL(copy).href);
  const $=i=>page.locator('#sw'+i),ui=async()=>{const o={};for(const i of ['Meta','Feed','Price','Status','Auto'])o[i]=await $(i).innerText();o.svg=await page.locator('#swCanvas svg').count();o.open=await page.locator('[data-open]').count();return o};
  await page.waitForTimeout(400);const s=[['0 с',await ui()]];
  const run=async sec=>{for(let i=0;i<sec;i++){now+=1000;await page.clock.runFor(1000);await page.waitForTimeout(25)}};
  if(first){good=false;await run(11);s.push(['11 с',await ui()])}
  await run(200);s.push(['+200 с',await ui()]);
  if(s.at(-1)[1].Auto==='Включить рынок'&&!first){good=true;await $('Auto').click();await page.waitForTimeout(400);s.push(['канал вернулся, нажали «Включить рынок»',await ui()])}
  console.log('##',name,'· удачных GET',ok,'· отказов',n,'· на секундах',at.join(','),'· чужих',other.length);for(const x of s)console.log(' ',JSON.stringify(x));
  await ctx.close();
 }}finally{await b.close();srv.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
```

</details>
