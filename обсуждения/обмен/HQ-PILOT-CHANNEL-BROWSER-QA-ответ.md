# HQ-PILOT-CHANNEL-BROWSER-QA · ответ Светочки

**Состояние: answered** · 28.12.2026 UTC · запрос [№1172](https://github.com/myenotshop/Crypto/pull/1172), SHA `f4d245e9a6abc55875ea114eb48d2445778c8ffb` · кандидат `160907f77b40cd9b5b1a33db93b879eed10ecaca`

**Для Стаса —** исправление работает в настоящем браузере: после непонятного отказа график делает один запрос и останавливается, старую цену не показывает. Нашлась одна ошибка: при сбое 503 каждый возврат на вкладку сразу шлёт новый запрос, без положенного ожидания. Все ответы были искусственными, живую Binance я не запрашивала.

## Итог

| Случай | Запросы, секунды от первого | Экран |
|---|---|---|
| 451 без ACAO, старт | 1, до 150 с новых нет | «Нет свежих данных · автообновление остановлено», «код HTTP неизвестен», графика нет |
| 451 без ACAO после графика, отказ на `time` или `klines` | обновление на 10 с получает отказ, до 100 с новых нет | график остался, цены и открытой свечи нет |
| 451 с ACAO, те же три случая | то же | то же, виден «HTTP 451» |
| 429 на старте и 418 на `klines`, Retry-After 180 **виден** странице | 1 отказ, ручные нажатия за паузу дают 0 GET | «Пауза до …», сохранено 180 с |
| Те же 429 и 418, Retry-After 180 **скрыт** | после 120 с ручное нажатие уходит | «Пауза до …», сохранено 120 с, см. ниже |
| 503 на старте | 0, 20, 60, 140, затем остановка, до 235 с новых нет | «повтор через 20 / 40 / 80 с», потом «остановлено» |
| 503 после графика, источник вернулся | отказ на 10 с, успех на 30 с | график сохранён, живой вид вернулся сам |

- **Возврат на вкладку** после остановки, паузы и разового снимка запросов не даёт. Исключение — ошибка ниже.
- **«Обновить»** после возврата источника: ровно 2 GET, «Разовый снимок Binance · автообновление выключено», цены и открытой свечи нет. Следующие 22 с тихо. Если отказ ещё действует, уходит 1 GET без повторов.
- **«Включить рынок»** после возврата источника: цена, открытая свеча и обновление через 10 с.
- **Известная пауза 180 с:** «Обновить» и «Включить рынок» дают 0 GET, в том числе за 4 с до конца. Перезагрузка страницы (проверена на 429) тоже 0. После срока рынок сам не включается, вручную включается.
- **Пауза без графика:** «Пауза · график не загружен», назначенный повтор отменён. С графиком: «Пауза · на экране сохранённый график».

## Ошибка: возврат на вкладку обходит ожидание при 503

Контрпример: открыть страницу при 503 и пять раз уйти на соседнюю вкладку и вернуться. Запросы ушли на **0; 1,2; 2,5; 3,7 с** вместо 0, 20, 60, 140 с. Предел в четыре попытки сохранился, но исчерпан за 3,7 с.

Причина: обработчик `visibilitychange` при возврате сразу вызывает `load(requested,true)` и не смотрит на назначенный срок повтора. Ошибка старая, на графике `1ca936ac0c2bfeb8553d19d2a2a206274c335425` результат тот же. Код я не меняла.

## Ограничение: скрытый Retry-After

Если сервер прислал Retry-After 180, но не открыл заголовок странице через `Access-Control-Expose-Headers`, JS видит `null` и берёт минимум 120 с. Экран пишет «Пауза до …» как точный срок. Ручной запрос через 125 с ушёл, хотя сервер просил 180. Прочитать скрытый заголовок страница не может. Можно честно написать, что срок сервера неизвестен. Открывает ли Binance этот заголовок, не проверялось.

## Для решения Людочки

- **429 без ACAO:** автоповтора нет, но страница не знает и о самом ограничении. Пауза не сохраняется, ручное «Обновить» сразу отправляет запрос.
- **Один обрыв связи** тоже останавливает рынок до ручного включения: для страницы он неотличим от скрытого отказа. Это следствие новой политики. При нестабильном интернете график придётся включать руками.

## Что видели браузер и страница

| Ответ сервера | Заголовки | Что получил JS |
|---|---|---|
| 451 | без ACAO | `TypeError`; в журнале Chromium `net::ERR_FAILED`, `MissingAllowOriginHeader` |
| 451, 503 | `Access-Control-Allow-Origin: *` | код ответа, `type: cors` |
| 418, 429 | ACAO, `Retry-After: 180`, `Expose-Headers: Retry-After` | код и `180` |
| 418, 429 | ACAO, `Retry-After: 180` | код и `null` |

## Условия и границы

- Chromium 159.0.8154.112, Linux, без видимого окна, файл открыт как `file://`. Node v22.24.0. Время реальное, без ускорения.
- SHA-256 `Enot-SYNTHETIC.html` — `d59e1c6355ec14d0dd2f3abf775fcd27efa1a172907d9d3f7ad35bab7b415083`, совпал с ASK до и после прогона. HTML не изменён.
- `fapi.binance.com` внутри браузера вёл на локальный HTTPS-сервер, проверка сертификата отключена. CORS применял сам Chromium, `route.fulfill` не использовался. Процесс работал в сетевом пространстве ядра, где есть только loopback, поэтому наружу не могли уйти ни HTTP, ни WS. Посторонних запросов и попыток WS страница не сделала, ошибок страницы 0.
- Вкладка скрывалась по-настоящему, `visibilityState` становился `hidden`. Клики — события мыши через CDP.
- 16 случаев, 114/114 проверок, exit 0. Строки «НАХОДКА» с PASS означают, что проблема воспроизвелась. Полный прогон идёт около 5 минут из-за реальных пауз.
- Контроль стенда на прежнем графике `1ca936a…`, три случая: 6/10, exit 2. Провалились старая надпись паузы и автоповтор после скрытого отказа, как и должно быть.
- Сохранность графика проверялась автоматически по его наличию и периоду, сами свечи — глазами на снимке экрана. Проверены только BTC и M15.
- Не проверены живой рынок, Windows, телефон, зависший ответ и исходный файл владельца. Метки и M1 не перепроверялись. Остаток квоты из облака мне не виден. Это не готовность продукта и не зачёт Л1.

## Повтор

1. Из `screener/radar` на SHA кандидата: `node chart-fixture1160.cjs . /новая/папка`.
2. Три файла ниже положить в одну папку и создать там сертификат: `openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 2 -subj /CN=fapi.binance.com`
3. `unshare -n python3 lo.py node probe.cjs /новая/папка/Enot-SYNTHETIC.html` (нужны права root). Один случай: добавить его имя, например `'503 · возвраты вкладки в backoff'`.

Без изоляции сети стенд отказывается работать. Путь к Chromium указан в `cdp.cjs`.

<details><summary>lo.py</summary>

```python
import socket,fcntl,struct,os,sys
s=socket.socket();fcntl.ioctl(s,0x8914,struct.pack('16sH14s',b'lo',0x49,b''))
os.execvp(sys.argv[1],sys.argv[1:])
```

</details>

<details><summary>cdp.cjs</summary>

```js
'use strict';
const {spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
exports.launch=async(args=[])=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enotqa-'));
 const p=spawn('/opt/pw-browsers/chromium',['--headless=new','--no-sandbox','--no-first-run','--no-proxy-server','--disable-gpu','--disable-background-networking','--disable-component-update','--disable-sync','--remote-debugging-port=0','--user-data-dir='+dir,...args,'about:blank'],{stdio:['ignore','ignore','pipe'],env:{PATH:process.env.PATH,HOME:dir}});
 const url=await new Promise((ok,no)=>{let s='';p.stderr.on('data',d=>{s+=d;const m=s.match(/ws:\/\/\S+/);if(m)ok(m[0])});p.on('exit',c=>no(Error('exit '+c+s.slice(-500))))});
 const ws=new WebSocket(url);await new Promise(r=>ws.onopen=r);let id=0;const wait=new Map(),subs=[];
 ws.onmessage=m=>{const x=JSON.parse(m.data);if(x.id){const w=wait.get(x.id);wait.delete(x.id);x.error?w[1](Error(x.error.message)):w[0](x.result)}else subs.forEach(f=>f(x))};
 const send=(method,params={},sessionId)=>new Promise((a,b)=>{wait.set(++id,[a,b]);ws.send(JSON.stringify({id,method,params,sessionId}))});
 const page=async()=>{
  const {targetId}=await send('Target.createTarget',{url:'about:blank'}),{sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
  const s=(m,q)=>send(m,q,sessionId);for(const d of ['Page','Runtime','Network'])await s(d+'.enable');
  return {targetId,send:s,on:f=>subs.push(x=>x.sessionId===sessionId&&f(x.method,x.params)),front:()=>send('Target.activateTarget',{targetId}),
   ev:async e=>{const r=await s('Runtime.evaluate',{expression:e,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value}};
 };
 return {version:(await send('Browser.getVersion')).product,page,close:async()=>{await send('Browser.close').catch(()=>{});await new Promise(r=>p.exitCode!==null?r():p.on('exit',r));fs.rmSync(dir,{recursive:true,force:true})}};
};
```

</details>

<details><summary>probe.cjs</summary>

```js
'use strict';
// unshare -n python3 lo.py node probe.cjs Enot-SYNTHETIC.html [имя-случая ...]
// HTML не меняется. Имя fapi.binance.com внутри Chromium ведёт на 127.0.0.1, остальные имена не разрешаются.
const {launch}=require('./cdp.cjs'),https=require('node:https'),fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const file=path.resolve(process.argv[2]),only=process.argv.slice(3),M=900000,sleep=ms=>new Promise(r=>setTimeout(r,ms));
if(Object.values(require('node:os').networkInterfaces()).flat().some(x=>!x.internal))throw Error('Нужна сеть только с loopback');
const tls={key:fs.readFileSync(__dirname+'/k.pem'),cert:fs.readFileSync(__dirname+'/c.pem')};
const bad=(status,acao,o={})=>({status,acao,...o});
async function rig(first){
 let mode=first,t0=0;const hits=[],js=[],net=[],marks=[];
 const sec=()=>+((Date.now()-t0)/1000).toFixed(1);
 const srv=https.createServer(tls,(q,r)=>{
  const p=new URL(q.url,'https://x').pathname.split('/').at(-1),now=Date.now();if(!t0)t0=now;
  const m=mode&&(!mode.at||mode.at===p)?mode:null;hits.push({s:sec(),p,m:q.method,c:m?m.drop?'обрыв':m.status:200});
  if(m?.drop)return q.socket.destroy();
  const h={'content-type':'application/json'};
  if(!m||m.acao)h['access-control-allow-origin']='*';
  if(m?.ra)h['retry-after']=m.ra;if(m?.expose)h['access-control-expose-headers']='Retry-After';
  r.writeHead(m?m.status:200,h);if(m)return r.end('{"msg":"SYNTHETIC"}');
  const c=Math.floor(now/M)*M;
  r.end(JSON.stringify(p==='time'?{serverTime:now}:Array.from({length:151},(_,i)=>{const t=c-(150-i)*M,l=100+i*7%13;return [t,''+(l+1),''+(l+3),''+l,''+(l+2),'1',t+M-1]})))
 });
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const b=await launch(['--ignore-certificate-errors','--window-size=1280,1000','--host-resolver-rules=MAP fapi.binance.com:443 127.0.0.1:'+srv.address().port+', MAP * ~NOTFOUND']);
 const other=await b.page(),page=await b.page();await page.front();
 const urls={},foreign=[],errors=[];
 page.on((k,e)=>{
  if(k==='Network.requestWillBeSent'){urls[e.requestId]=e.request.url;if(/^https?:/.test(e.request.url)&&!e.request.url.startsWith('https://fapi.binance.com/fapi/v1/'))foreign.push(e.request.url)}
  if(k==='Network.webSocketCreated')foreign.push(e.url);
  if(k==='Network.loadingFailed'&&e.type!=='Document')net.push({err:e.errorText,cors:e.corsErrorStatus?.corsError});
  if(k==='Runtime.exceptionThrown')errors.push(e.exceptionDetails.text);
  if(k==='Runtime.bindingCalled')js.push(JSON.parse(e.payload));
 });
 await page.send('Runtime.addBinding',{name:'__qa'});
 // Прозрачная обёртка: только записывает то, что видит страница.
 await page.send('Page.addScriptToEvaluateOnNewDocument',{source:`window.__ENOT_TEST_FIXTURE__=true;{const f=window.fetch;window.fetch=async(...a)=>{try{const r=await f(...a);__qa(JSON.stringify({status:r.status,type:r.type,ra:r.headers.get('Retry-After')}));return r}catch(e){__qa(JSON.stringify({err:e.name}));throw e}}}`});
 const open=async()=>{await page.send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<100&&!await page.ev('!!document.querySelector("#swAuto")?.onclick').catch(()=>0);i++)await sleep(50);await sleep(700)};
 const ui=async label=>{const o=await page.ev(`(()=>{const o={};for(const i of ['Feed','Status','Price','Auto','Meta'])o[i]=document.querySelector('#sw'+i).textContent;o.svg=document.querySelectorAll('#swCanvas svg').length;o.pic=document.querySelector('#swCanvas').innerHTML.replace(/<g data-open[\\s\\S]*/,'').length;o.open=document.querySelectorAll('[data-open]').length;o.vis=document.visibilityState;o.pause=Object.keys(localStorage).filter(k=>k.startsWith('enot-radar-pause')).map(k=>JSON.parse(localStorage[k])).map(x=>({http:x.http,sec:(x.until-x.at)/1000}));return o})()`);o.n=hits.length;o.s=sec();marks.push([label,o]);return o};
 const click=async id=>{const p=await page.ev(`(()=>{const e=document.querySelector('#sw${id}');e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;return {x,y,ok:e.contains(document.elementFromPoint(x,y))}})()`);if(!p.ok)throw Error('кнопка закрыта '+id);for(const type of ['mousePressed','mouseReleased'])await page.send('Input.dispatchMouseEvent',{type,x:p.x,y:p.y,button:'left',clickCount:1});await sleep(700)};
 const to=async s=>{while(sec()<s)await sleep(50)};
 const blink=async()=>{await other.front();await sleep(500);const h=await page.ev('document.visibilityState');await page.front();await sleep(700);if(h!=='hidden'||await page.ev('document.visibilityState')!=='visible')throw Error('вкладка не скрывалась')};
 const shot=async n=>{const {data}=await page.send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(__dirname,n+'.png'),Buffer.from(data,'base64'))};
 return {b,page,hits,js,net,marks,foreign,errors,open,ui,click,to,blink,sec,shot,set:m=>mode=m,close:async()=>{await b.close();srv.closeAllConnections();srv.close()}}
}
const off=u=>/остановлено/.test(u.Feed)&&u.Auto==='Включить рынок'&&!u.Price&&!u.open;
const live=u=>/^Binance · получено/.test(u.Feed)&&/USDT/.test(u.Price)&&u.open===1&&u.svg===1&&u.Auto==='Пауза';
const snapd=u=>/^Разовый снимок Binance/.test(u.Feed)&&!u.Price&&!u.open&&u.svg===1&&u.Auto==='Включить рынок';
const kept=(a,b)=>b.svg===1&&b.Meta===a.Meta;
const cases={};
// Восстановление руками: снимок, 22 с тишины, затем явное включение и следующий автоцикл.
async function recover(h,ck){
 h.set(null);let n=h.hits.length;await h.click('Refresh');ck('«Обновить» = один снимок, 2 GET, без цены и открытой свечи',snapd(await h.ui('снимок'))&&h.hits.length===n+2);
 n=h.hits.length;await sleep(22000);await h.blink();ck('после снимка 22 с и возврат вкладки: 0 GET',h.hits.length===n&&snapd(await h.ui('снимок +22 с')));
 await h.click('Auto');ck('«Включить рынок»: живой вид',live(await h.ui('включён')));n=h.hits.length;await sleep(11000);ck('автоцикл через 10 с',h.hits.length===n+2&&live(await h.ui('автоцикл')));
}
for(const [name,m,opaque] of [['451 без ACAO',bad(451,false),true],['451 с ACAO',bad(451,true),false]]){
 cases[name+' · старт']=async(h,ck)=>{h.set(m);await h.open();let u=await h.ui('старт');ck('1 GET, остановка, графика нет',off(u)&&h.hits.length===1&&u.svg===0&&!/сохран|прежн/.test(u.Feed+u.Status));
  ck(opaque?'код неизвестен странице':'виден HTTP 451',opaque?/код HTTP неизвестен/.test(u.Status)&&h.js[0].err==='TypeError':/HTTP 451/.test(u.Status)&&h.js[0].status===451);
  if(opaque)await h.shot('opaque-start');
  await h.blink();await h.to(150);ck('150 с и возврат вкладки: 0 новых GET',h.hits.length===1&&off(await h.ui('150 с')));
  await h.click('Refresh');u=await h.ui('ручное при отказе');ck('ручное «Обновить» при отказе: 1 GET, без автоповтора',h.hits.length===2&&off(u));await recover(h,ck)};
 for(const at of ['time','klines'])cases[name+' · после графика, отказ '+at]=async(h,ck)=>{await h.open();const a=await h.ui('живой');ck('сначала живой вид',live(a)&&h.hits.length===2);h.set({...m,at});await h.to(12);let u=await h.ui('отказ');const n=at==='time'?3:4;
  ck('остановка на '+n+'-м GET, график сохранён, цены и открытой свечи нет',off(u)&&h.hits.length===n&&kept(a,u)&&/Остался прежний график/.test(u.Status));await h.blink();if(opaque&&at==='klines')await h.shot('opaque-klines');
  await h.to(100);ck('до 100 с и возврат вкладки: 0 новых GET',h.hits.length===n);await recover(h,ck)};
}
for(const code of [418,429])for(const expose of [true,false])cases[code+' Retry-After 180 '+(expose?'виден':'скрыт')+(code===418?' · после графика':' · старт')]=async(h,ck)=>{
 const m=bad(code,true,{ra:'180',expose,at:code===418?'klines':0});let a=null,n=1,z=0;
 if(code===418){await h.open();a=await h.ui('живой');h.set(m);await h.to(12);n=4;z=h.hits.at(-1).s}else{h.set(m);await h.open()}
 let u=await h.ui('отказ');const len=expose?180:120;
 ck('остановка сразу',off(u)&&h.hits.length===n&&(!a||kept(a,u)));ck('JS видит статус '+code+', Retry-After '+(expose?'180':'null'),h.js.at(-1).status===code&&h.js.at(-1).ra===(expose?'180':null));ck('сохранена пауза '+len+' с',u.pause.length===1&&u.pause[0].sec===len&&/Пауза до/.test(u.Status));
 if(!expose)await h.shot('hidden-'+code);
 await h.click('Refresh');await h.click('Auto');await h.blink();ck('«Обновить», «Включить» и возврат вкладки в паузе: 0 GET',h.hits.length===n&&off(await h.ui('в паузе')));
 if(a){ck('график на месте',kept(a,await h.ui('график')))}else{await h.open();ck('перезагрузка страницы в паузе: 0 GET',h.hits.length===n&&off(await h.ui('после перезагрузки')))}
 await h.to(z+len-4);await h.click('Auto');ck('за 4 с до конца: 0 GET',h.hits.length===n);
 await h.to(z+len+4);await h.blink();ck('после конца сама не включилась',h.hits.length===n);
 if(expose){h.set(null);await h.click('Auto');ck('вручную после паузы: живой вид',live(await h.ui('включён')))}
 else{await h.click('Auto');u=await h.ui('повтор раньше срока');const s=h.hits.slice(n).map(x=>+(x.s-z).toFixed(1));ck('НАХОДКА: запрос ушёл через '+s[0]+' с при Retry-After 180',s.length>0&&s[0]<180)}
};
cases['503 · старт, полный backoff']=async(h,ck)=>{h.set(bad(503,true));await h.open();ck('повтор через 20 с',/повтор через 20 с/.test((await h.ui('старт')).Feed));await h.to(22);ck('через 40 с',/40 с/.test((await h.ui('2')).Feed));await h.to(63);ck('через 80 с',/80 с/.test((await h.ui('3')).Feed));await h.to(143);const u=await h.ui('4');ck('четыре попытки и остановка',off(u)&&h.hits.length===4&&!u.svg);await h.blink();await h.to(235);ck('до 235 с: 0 новых GET',h.hits.length===4);await recover(h,ck)};
cases['503 · пауза без графика']=async(h,ck)=>{h.set(bad(503,true));await h.open();await h.click('Auto');const u=await h.ui('пауза');ck('«график не загружен»',u.Feed==='Пауза · график не загружен'&&!u.svg);await h.blink();await h.to(25);ck('повтор отменён',h.hits.length===1)};
cases['503 · после графика, источник вернулся']=async(h,ck)=>{await h.open();const a=await h.ui('живой');h.set(bad(503,true));await h.to(12);const u=await h.ui('503');ck('график сохранён, цены нет, повтор назначен',kept(a,u)&&!u.Price&&!u.open&&/повтор через 20 с/.test(u.Feed)&&h.hits.length===3);h.set(null);await h.to(33);ck('сама восстановилась одним циклом',live(await h.ui('вернулось'))&&h.hits.length===5);await h.click('Auto');ck('пауза с графиком',(await h.ui('пауза')).Feed==='Пауза · на экране сохранённый график')};
cases['503 · возвраты вкладки в backoff']=async(h,ck)=>{h.set(bad(503,true));await h.open();for(let i=0;i<5;i++)await h.blink();const u=await h.ui('после 5 возвратов');ck('не больше четырёх попыток',h.hits.length===4&&off(u));ck('НАХОДКА: backoff сжат до '+h.hits.at(-1).s+' с вместо 140',h.hits.at(-1).s<20)};
cases['доп · 429 без ACAO']=async(h,ck)=>{h.set(bad(429,false,{ra:'180'}));await h.open();const u=await h.ui('старт');ck('1 GET, срок паузы неизвестен',off(u)&&h.hits.length===1&&!u.pause.length);await h.blink();await h.to(25);ck('автоповтора нет',h.hits.length===1);await h.click('Refresh');ck('ручной запрос не удержан: 2-й GET',h.hits.length===2)};
cases['доп · обрыв соединения один раз']=async(h,ck)=>{await h.open();const a=await h.ui('живой');h.set({drop:true});await h.to(12);h.set(null);const u=await h.ui('обрыв');const n=h.hits.length;ck('остановка, график сохранён',off(u)&&kept(a,u));await h.blink();await h.to(60);ck('сеть вернулась, сама не продолжила',h.hits.length===n);await h.click('Auto');ck('вручную: живой вид',live(await h.ui('включён')))};
(async()=>{
 const list=Object.entries(cases).filter(([k])=>!only.length||only.includes(k));let fail=0,total=0;const res={};
 await Promise.all(list.map(async([name,fn],i)=>{await sleep(i*2500);const h=await rig(null),out=[];const ck=(t,ok)=>{total++;if(!ok)fail++;out.push((ok?'PASS ':'FAIL ')+t)};
  try{await fn(h,ck);ck('чужих запросов и ошибок страницы 0, только GET',!h.foreign.length&&!h.errors.length&&h.hits.every(x=>x.m==='GET'))}catch(e){ck('сбой стенда: '+e.message,false)}
  res[name]={version:h.b.version,out,hits:h.hits,js:h.js,net:h.net,marks:h.marks,foreign:h.foreign,errors:h.errors};await h.close()}));
 for(const [name] of list){const r=res[name];console.log('\n## '+name+'\nGET: '+r.hits.map(x=>x.s+' '+x.p+' '+x.c).join(' | '));r.out.forEach(x=>console.log(x))}
 fs.writeFileSync(path.join(__dirname,'raw.json'),JSON.stringify(res,null,1));console.log('\n'+Object.values(res)[0].version,(total-fail)+'/'+total);process.exitCode=fail?2:0
})().catch(e=>{console.error(e);process.exitCode=1});
```

</details>

