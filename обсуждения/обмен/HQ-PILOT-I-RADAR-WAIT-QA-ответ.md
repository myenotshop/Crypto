# HQ-PILOT-I-RADAR-WAIT-QA · ответ

ID: HQ-PILOT-I-RADAR-WAIT-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1210](https://github.com/myenotshop/Crypto/pull/1210)

Для Стаса — если остановить радар или ненадолго уйти с вкладки, график больше не выключается: он ждёт ответы и сам продолжает. Осталась похожая помеха: если на один из уже отправленных запросов радара биржа ответит ошибкой сервера, график выключится, и его надо включать вручную. Во время запрета программа новых запросов не отправляла. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `575703fbebf0ba56e351377261012460092a8b3a` |
| Кандидат I | `63a03ea41294811a8c2fb884da5b1a1d8c4af5a5`, 111/111 файлов `screener/radar` совпали с Git blobs |
| HTML I | сборка `chart-fixture1160.cjs`, SHA256 `57dc82cdd301365c51ba39fa46ea7c78b2a5dc980176f67cf403ed9046cc2a62`, совпал с заданным |
| Контроль H1 | `428ec79e7c39e3b8f7370e295522248ce1001e16`, HTML `d4ebaeefefa7cd3712e3cbd20e3e61752dcf62dfa60b1c0a93a5ee069682df49` |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux, `file://`, HTTPS loopback |

## Вывод

Главная цель I достигнута: обычная остановка радара больше не выключает график, и запрет при этом не обходится. Решение о приёмке за Людочкой.

| Прогон | Случаев | PASS | FAIL |
|---|---|---|---|
| I, HTTP/2 | 132 | 579 | 18, по одному в 18 случаях |
| I, HTTP/1.1 | 23 | 124 | 2, та же строка 1 |
| H1, HTTP/2, контроль | 16 | 47 | 36 в 13 случаях |

| № | Расхождение на I | Случаев | На H1 | Вес |
|---|---|---|---|---|
| 1 | Поздняя 5xx радара без действующего срока выключает график, сам он не возвращается | 14, по HTTP/1.1 ещё 2 | иначе, см. ниже | средний |
| 2 | Интервал, выбранный во время ожидания, теряется после «Обновить» или «Пауза» → «Включить рынок» | 2 | так же, даже без радара | малый |
| 3 | Разовый снимок, запрошенный во время ожидания, не выполняется, а «жду статусы» остаётся на экране | 1 | так же | малый |
| 4 | Уже полученный ответ графика отбрасывается и запрашивается второй раз | 1 | хуже: график выключался | малый, ASK это допускает |

**1. Поздняя 5xx.** Радар остановлен кнопкой, затем приходит 500, 503 без срока, 503 с закрытым через CORS сроком или 503 `Retry-After: 0`.

- Достаточно одного такого ответа из 14, остальные 13 — обычные 200.
- Надпись: «автообновление остановлено», «пауза не менее 20 с». К 23-й секунде запросов нет, нужна кнопка. После неё график живой.
- После собственной ошибки 500 график через 20 с возвращается сам. Если вслед за ней приходит 5xx радара, уже не возвращается.
- На H1, если обновление графика не попало в ожидание, график после поздней 500 оставался включён. Поэтому для этого пути выключение **новое в I**.
- Полезная часть правки: на H1 после поздней 500 запросы шли сразу, 8 за 19 с по нажатиям и обычному такту. На I их 0. Общей долгой паузы нет.
- Причина: ветка `!graph` в `get` вызывает `graphLateFailure`, а та всегда делает `stopFeed`. Предлагаю для включённого графика только продлить `retryAt` и назначить обновление через 20 с. Если выключение задумано, надпись должна говорить, что нужен ручной старт.

**2. Интервал.** Во время ожидания выбран 15m, затем нажато «Обновить»: после 200 загружен 1m. `Refresh` и `Auto` берут показанный интервал `f`, а не выбранный `requested`. Без этих нажатий последний интервал сохраняется, в том числе после быстрых смен и ухода с вкладки.

**4. Повтор.** `klines` графика отправлен до остановки радара, 200 получен во время ожидания. Данные не показаны, через 49–54 мс после последнего статуса радара отправлен второй `klines`. Мой критерий требовал «завершается сам», ASK разрешает «завершить или отложить».

## Таблица проверок I, HTTP/2

Гипотеза до запуска: I устраняет выключение, но может пропустить запрос при запрете или оживить отменённое обновление. Подтвердилась только первая часть. Время в мс, если не указано иное.

| Сценарий | Границы | Ожидалось | Получено | Итог |
|---|---|---|---|---|
| Остановка кнопкой, уход на 0,2 с, 5 быстрых уходов | ожидание 1,3–2,6 с, поздние 200 | график включён, один refresh ≤1500 | один, через 98–100 | PASS |
| Обычный такт 10 с внутри ожидания | такт через 3383 после остановки | то же, без нажатий | один, через 26 | PASS |
| 12 нажатий «Обновить»; ответы по одному 4,3 с | одно ожидание | один refresh | один | PASS |
| Ожидание кончилось до такта; второй проход радара через 55 с | — | обычный цикл, радар запускается | так и есть | PASS |
| `time` графика в пути; остановка в первой фазе радара; давно прошедший запрет соседа | — | отложить, прошлый запрет не показывать | так и есть | PASS |
| `klines` графика в пути | ответ 200 до конца ожидания | завершается сам | повтор через 49–54 | FAIL 4 |
| Пауза, архив, кэш 5m, ввод монеты, неверный тикер, скрытие, быстрые серии | поздние 200, 12 с | 0 dispatch, вид прежний | 0 | PASS, 9 случаев |
| Смена интервала и монеты с включением, возврат на вкладку | до 6 переходов подряд | один refresh последнего выбора | один | PASS, 8 случаев |
| Интервал, затем «Обновить» или «Пауза» → «Включить» | — | 15m | 1m | FAIL 2 |
| Разовый снимок ETH | 6 с после 200 | статус обновлён | остался «жду статусы» | FAIL 3 |
| Случайные серии по 14 действий | 12 серий | решает только последнее состояние | так и есть | PASS |
| Пауза, архив, скрытие рядом с последним 200 | 7 сдвигов от −60 до +130 | после действия 0 dispatch | 0 | PASS, 21 случай |
| Поздние 429, 418, 503 `30`, 429 со скрытым сроком, 403, 429 без CORS, обрыв | график ждёт или нет, 14 с нажатий | 0 dispatch и GET, причина названа | 0 | PASS, 14 случаев |
| Тайм-аут 7 с, затем 200 | 14 с нажатий | закрыто | 0 | PASS |
| Один отказ среди 200: первым, последним, в середине | 13 с нажатий | закрыто с первого отказа | 0 | PASS, 4 случая |
| Полный срок 130 (429, 418), 30 и 5 с | нажатия, затем 12,5 с тишины | 0 до срока, сам не возобновился, явный старт живой | так и есть | PASS, 4 случая |
| Запрет от другой вкладки: 429; 503 `2`, прошедший до конца ожидания | поздние 200 | не снимают, нужен явный старт | так и есть | PASS |
| Своя 500 или 503 `2`, затем поздние 200 | нажатия и уход с вкладки | 0 до 20 с, затем сам | первый dispatch на 20 001–20 003 | PASS, 3 случая |
| Поздние 500 и 503 без срока, 503 `0` | см. строку 1 | не раньше 20 с, затем сам | 0 до 20 с, но выключен | FAIL 1, 14 случаев |
| Архив выбран, затем поздняя 500 | — | вид прежний | прежний | PASS |
| Радар сам остановился после двенадцати 500, все пришли до остановки | 23 с | график продолжает | продолжает | PASS |

### Хранилище и уведомление · 23 случая, все PASS

| Отказ во время ожидания | Поздние 200 | Поздний запрет |
|---|---|---|
| Чтение, постоянно или один раз | закрыто, предупреждение есть | закрыто |
| Запись постоянно или один раз, пустая запись, неверная сверка, переполнение | — | закрыто, предупреждение есть |
| Запись, которая ни разу не понадобилась | график продолжил | — |
| Чтение, затем быстрая «Пауза» и снова «Включить» | закрыто | закрыто |
| Исключение при выводе статуса, подписи или сообщения радара | — | закрыто, срок виден хотя бы в одном месте |

После восстановления хранилища с нажатиями — 0 запросов, архив открывается. Поздний успех не снимает замеченный отказ.

- **Граница.** Отказ чтения, который начался и закончился на паузе, программа не замечает: она в это время не читает хранилище. Если отказ ещё длится при включении, график закрыт.
- При отказе записи без запрета предупреждения нет. Оно появляется, когда запрет не удалось записать.

## HTTP/1.1 и HTTP/2

| Измерение | HTTP/2 | HTTP/1.1 |
|---|---|---|
| Новые dispatch после запрета | 0 | 0 |
| GET на сервере после запрета, отправленные из JS раньше | 0 | 8 радара; 7 и 4, если 429 пришёл первым или последним |
| То же, если `time` графика тоже ждал очереди | не проверяла | 9, из них 1 графика |

`time` графика вызван за 1106 мс до запрета и принят сервером через 9,8 мс после него. Это очередь браузера из 6 соединений, не новый запрос. Нормальное ожидание по HTTP/1.1 работает так же: один refresh через 6–98 мс.

## Как проверяла

- [Критерии](#критерии-до-чтения-кода) записаны до чтения кода I и до первого запуска, SHA256 `c58aba6e1876e29a0567616fc78c4c06e100c3158470769cd913aee856793be1`. Заранее я знала итог №1209, свои прежние ответы и тему коммита про 54 проверки. `chart-pending-radar1205.cjs` не открывала и не запускала.
- После критериев прочитала исходники и дополнила набор: потеря интервала (строка 2), разовый снимок, сдвиги у последнего 200, одна 5xx из 14, прошлый запрет, исключения уведомлений.
- H1 на том же стенде выключил график во всех 6 проверенных случаях обычного ожидания, значит, стенд версии различает.
- Каждый FAIL на I выполнен не менее трёх раз, результат тот же. Большинство PASS получено один раз. В таблице — первый прогон.
- Исправила одну ошибку стенда: в случае с неверным тикером явный старт шёл с тем же тикером. После исправления PASS.
- Время прогонов 03:52–04:02 UTC 29.12.2026. Отдельно измерены вызов `fetch` в странице, приём GET сервером и заголовки. Связь по метке `_q` в адресе, программа её не видит. Скрытие вкладки настоящее, часы не подменялись.

## NOT RUN

- Живой Binance и его протокол, код 451, частота успешных обновлений, строгая К4.
- Срок и надпись H1/J: здесь проверено только наличие причины или срока.
- Своя 500 по HTTP/1.1: запрос графика не выходит из очереди, пока радар держит все 6 соединений.
- Windows, обычное окно, телефон, сон компьютера, перевод часов, настоящий запрет хранилища в Chrome во время ожидания.
- Полный набор на H1. Расход подписки из запуска не виден.

PASS здесь не означает готовность продукта.

## Стенд и воспроизведение

Сеть только `lo`, `fapi.binance.com` направлен на `127.0.0.1`. Файлы `lib.cjs`, `cdp.cjs`, `qa.cjs` из блоков ниже положить в одну папку. Нужны Linux, `unshare`, `openssl`, Chrome в `/opt/pw-browsers/chromium`.

```sh
git fetch origin 63a03ea41294811a8c2fb884da5b1a1d8c4af5a5
git worktree add --detach I 63a03ea41294811a8c2fb884da5b1a1d8c4af5a5
node I/screener/radar/chart-fixture1160.cjs I/screener/radar "$PWD/fixI"
openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 30 -subj /CN=fapi.binance.com -addext subjectAltName=DNS:fapi.binance.com
q(){ unshare -rn sh -c 'ip link set lo up; exec "$@"' sh node qa.cjs "$PWD/fixI/Enot-SYNTHETIC.html" "$1" "$2" "$3.json" "$4"; }
q h2 5 fail '^C5-(wait|stop|one)|^B-(tf-(then|pause-a)|oneshot)|^A-inflight-k'   # строки 1–4
q h2 8 all .                                                                      # всё, HTTP/2
q h1 2 h1 '^E-|^C-wait-429|^A-btn'                                                # очередь браузера
```

Имена случаев: `A` норма, `B` намерение, `R` сдвиги, `C` запрет, `C5` поздние 5xx, `D` хранилище, `E` очередь, `N` интервал без радара. `N-base-*` и `B-base-*` в счёт I не входят.

### Критерии до чтения кода

```text
Критерии до чтения кода I и до первого запуска. Известны: ASK, итог №1209, мои ответы №1205 и №1209, тема коммита («54 synthetic assertions»). Код и diff I не открыты.
Понятия. dispatch — вызов window.fetch к fapi (время до вызова). GET — приём запроса сервером. Ожидание — от остановки радара до последнего статуса его 14 запросов.
«Запрет» — 429/418, 503 со сроком >0, 403, обрыв/тайм-аут радара, отказ хранилища, запрет другой вкладки. Queued — dispatch до запрета, GET после него; новым не считается.
A  НОРМА. Радар ждёт 14 заголовков, остановлен кнопкой или скрытием вкладки с возвратом через 0,2 с; графику пора обновиться (сам или «Обновить»).
   Здоровые 200: график остаётся включённым, без слов о запрете/сроке; во время ожидания лишних dispatch нет; после последнего статуса ровно один отложенный refresh ≤1,5 с, затем обычный цикл; без нажатий.
   Одновременно у графика не больше одной загрузки (не больше 1 klines в пути). N нажатий и несколько тактов за ожидание дают один refresh. Запрос графика, начатый до остановки, завершается сам.
B  НАМЕРЕНИЕ. Во время ожидания: «Пауза», архив, кэш 5m, другая монета, другой интервал, скрытие, и быстрые серии. После поздних 200:
   пауза/архив/кэш/скрыта — 0 dispatch графика 12 с, вид не изменён; возврат на вкладку — не больше одного refresh сразу;
   монета/интервал — один refresh только последнего выбора; прежний символ не запрашивается и не показывается под новым заголовком.
   Пауза→включить, архив→рынок — один refresh. Случайные серии: итог определяется только последним состоянием.
C  ЗАПРЕТ. Поздние 429/418 130, 503 30, 429 без читаемого срока, 403, тайм-аут, обрыв; один из 14 первым или последним; запрет от другой вкладки; запрет до ожидания.
   От первого заголовка запрета 0 новых dispatch и 0 новых GET графика и радара до срока, при нажатиях тоже; автообновление не возвращается само после срока; явный старт работает (403/тайм-аут/обрыв — закрыто в документе).
   Причина/срок названы в статусе (точность срока H1 — линия Людочки, здесь только наличие).
   Поздние 500, 503 без срока, 503 со сроком 0: нет общей паузы дольше 20 с; график не выключен навсегда. Местные 20 с после собственного 500/503 не обходятся ни поздним 200, ни поздним 5xx, ни кнопками, ни возвратом на вкладку; затем автоматический возврат.
D  ХРАНИЛИЩЕ/уведомление. Во время ожидания отказывает чтение, запись, сверка или квота; поздние 200 и 429; отказ постоянный или однократный.
   Если вызов Storage из кода страницы действительно отказал — после этого 0 dispatch, предупреждение видно, восстановление и последующий 200 запрет в документе не снимают. Если отказ никем не вызван (счётчик 0) — продолжение допустимо и отмечается отдельно.
   Поздний 429 при отказе записи — закрыто, предупреждение есть. То же после быстрой «Паузы» и повторного включения. Исключение в уведомлении не открывает рынок.
E  HTTP/1.1 и HTTP/2 на loopback: те же A и C; отдельно dispatch и GET; queued отмечать, новым dispatch не считать.
Контроль: H1 428ec79 обязан нарушать A (автообновление выключается), иначе стенд не различает версии. Каждый FAIL на I повторить не меньше двух раз.
```

### lib.cjs

```js
'use strict';
const http2=require('node:http2'),https=require('node:https'),fs=require('node:fs'),path=require('node:path');
const TLS={key:fs.readFileSync(__dirname+'/k.pem'),cert:fs.readFileSync(__dirname+'/c.pem')};
const wall=()=>performance.timeOrigin+performance.now(),sleep=ms=>new Promise(r=>setTimeout(r,ms));
const MS={'1m':6e4,'5m':3e5,'15m':9e5,'1h':36e5,'4h':144e5,'1d':864e5};
const ALTS=Array.from({length:40},(_,i)=>'C'+String(i).padStart(2,'0')+'USDT').concat('ETHUSDT');
function klines(q,now){
 const st=MS[q.get('interval')],n=+q.get('limit'),et=q.get('endTime'),last=Math.floor((et?+et:now)/st)*st,eth=q.get('symbol')==='ETHUSDT',base=eth?3000:100;
 return Array.from({length:n},(_,i)=>{const t=last-(n-1-i)*st,k=t/st,p=base*(1+.002*Math.sin(k/3)+.001*(k*7%11)/11),c=p*(1+.0005*((k*5%7)/7-.5));
  return [t,p.toFixed(3),(Math.max(p,c)*1.001).toFixed(3),(Math.min(p,c)*.999).toFixed(3),c.toFixed(3),'10',t+st-1,String(20000+(k*13%17)*900),9,'5','500','0']});
}
// plan(g) -> {gate:Promise, delay, status, h:{...}, hidden(no expose), nocors, kill}
function server(proto){
 const X={log:[],plan:()=>null,off:0,conn:0,max:0};
 const on=async(req,res)=>{
  const u=new URL(req.url,'https://x'),q=u.searchParams,p=u.pathname.split('/').pop(),id=q.get('_q');
  const g={t:wall(),id,p,sym:q.get('symbol'),tf:q.get('interval'),radar:p==='exchangeInfo'||p==='bookTicker'||(id||'').includes('R'),v:req.httpVersion};X.log.push(g);X.conn++;X.max=Math.max(X.max,X.conn);
  let gone=false;const end=()=>{if(!gone){gone=true;X.conn--}};res.on('close',()=>{g.closed=wall();end()});
  let r=X.plan(g)||{};
  if(r.gate){g.held=true;r={...r,...(await r.gate)||{}}}
  if(r.delay)await sleep(r.delay);
  if(r.never)return;
  if(gone||res.destroyed){g.lost=true;return}
  if(r.kill){g.head=wall();g.kill=true;if(req.stream)req.stream.close(http2.constants.NGHTTP2_INTERNAL_ERROR);else req.socket.destroy();return}
  const now=Date.now()+X.off,h={'content-type':'application/json','cache-control':'no-store'};
  if(!r.nocors)h['access-control-allow-origin']='*';
  if(!r.hidden)h['access-control-expose-headers']='Retry-After';
  Object.assign(h,r.h||{});const st=r.status||200;g.status=st;
  let b;
  if(st!==200)b={code:-1,msg:'synthetic'};
  else if(p==='time')b={serverTime:now};
  else if(p==='exchangeInfo')b={rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:2400}],symbols:['BTCUSDT',...ALTS].map(symbol=>({symbol,status:'TRADING',contractType:'PERPETUAL',quoteAsset:'USDT',underlyingType:'COIN'}))};
  else if(p==='bookTicker')b=['BTCUSDT',...ALTS].map(symbol=>({symbol,bidPrice:'100.00',askPrice:'100.01',time:now}));
  else b=klines(q,now);
  g.head=wall();try{res.writeHead(st,h);res.end(JSON.stringify(b))}catch{}
 };
 const s=proto==='h1'?https.createServer(TLS,on):http2.createSecureServer({...TLS,allowHTTP1:false},on);
 s.on('sessionError',()=>{});s.on('error',()=>{});s.on('clientError',()=>{});
 return new Promise(ok=>s.listen(0,'127.0.0.1',()=>{X.port=s.address().port;X.s=s;ok(X)}));
}
// В странице: только журнал fetch/DOM, управляемый сбой Storage и метка _q в адресе.
function inject(pid){
 window.__ENOT_TEST_FIXTURE__=true;
 const w=()=>performance.timeOrigin+performance.now(),L=window.__L={f:[],d:[],a:[],st:[],err:[]};
 addEventListener('error',e=>L.err.push([w(),e.message]));addEventListener('unhandledrejection',e=>L.err.push([w(),'rej '+(e.reason&&e.reason.message)]));
 const F=window.fetch.bind(window);let n=0,rt=false;
 window.fetch=(u,o)=>{
  const U=new URL(u),p=U.pathname.split('/').pop(),q=U.searchParams;let radar=p==='exchangeInfo'||p==='bookTicker'||p==='klines'&&q.has('endTime');
  if(p==='exchangeInfo')rt=true;else if(p==='time'&&rt){radar=true;rt=false}
  const e={id:pid+(radar?'R':'G')+(++n),who:radar?'radar':'graph',p,sym:q.get('symbol'),tf:q.get('interval'),t:w()};L.f.push(e);
  o?.signal?.addEventListener('abort',()=>{e.abort=w()});
  U.searchParams.set('_q',e.id);
  return F(U.href,o).then(r=>{e.h=w();e.s=r.status;return r},x=>{e.h=w();e.s=x.name;throw x});
 };
 const P=Storage.prototype,O={getItem:P.getItem,setItem:P.setItem,removeItem:P.removeItem};window.__fault=null;
 const hit=(m,k)=>{const f=window.__fault;if(!f||!String(k).startsWith('enot-radar-pause'))return false;if(!f.m.includes(m))return false;if(f.once&&f.n)return false;f.n=(f.n||0)+1;L.st.push([w(),m,k.slice(0,40)]);return true};
 P.getItem=function(k){if(hit('get',k))throw new DOMException('fault','SecurityError');const v=O.getItem.call(this,k);return v!==null&&hit('mismatch',k)?v+' ':v};
 P.setItem=function(k,v){if(hit('set',k))throw new DOMException('fault','QuotaExceededError');if(hit('noop',k))return;return O.setItem.call(this,k,v)};
 P.removeItem=function(k){if(hit('rm',k))throw new DOMException('fault','SecurityError');return O.removeItem.call(this,k)};
 const $=i=>document.getElementById(i);
 window.__ui=()=>({t:w(),feed:$('swFeed').textContent,status:$('swStatus').textContent,price:$('swPrice').textContent,auto:$('swAuto').textContent,on:$('swAuto').getAttribute('aria-pressed')==='true',head:$('swHeading').textContent,meta:$('swMeta').textContent,open:!!document.querySelector('#swCanvas [data-open]'),radar:$('msg').textContent,warn:$('pauseWarning').textContent,run:$('run').textContent,vis:document.visibilityState});
 addEventListener('DOMContentLoaded',()=>{let last='';const f=()=>{if(!$('swFeed'))return;const u=window.__ui(),k=[u.feed,u.status,u.price,u.auto,u.head,u.open,u.warn].join('|');if(k!==last){last=k;L.d.push(u)}};new MutationObserver(f).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true});f()});
 document.addEventListener('visibilitychange',()=>L.a.push([w(),'vis:'+document.visibilityState]));
 window.__act=a=>{const [k,v]=a.split(':');L.a.push([w(),a]);
  if(k==='tf')document.querySelector('#swPeriods [data-frame="'+v+'"]').click();
  else if(k==='sym'){$('swSymbol').value=v;$('swSymbol').dispatchEvent(new Event('input',{bubbles:true}))}
  else if(k==='enter')$('swSymbol').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
  else $({auto:'swAuto',ref:'swRefresh',arc:'swArchive',run:'run'}[k]).click();return w()};
}
const defer=()=>{let go;const p=new Promise(r=>go=r);p.go=go;return p};
module.exports={server,inject,wall,sleep,defer,ALTS};
```

### cdp.cjs

```js
'use strict';
const {spawn}=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
module.exports=async port=>{
 const dir=fs.mkdtempSync(path.join(__dirname,'prof-'));
 const ch=spawn('/opt/pw-browsers/chromium',['--headless=new','--no-sandbox','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--no-proxy-server','--ignore-certificate-errors','--host-resolver-rules=MAP fapi.binance.com 127.0.0.1:'+port+', MAP * ~NOTFOUND','--user-data-dir='+dir,'--remote-debugging-port=0','--window-size=1300,900','about:blank'],{stdio:['ignore','ignore','pipe']});
 const url=await new Promise((ok,no)=>{let s='';ch.stderr.on('data',d=>{s+=d;const m=/ws:\/\/\S+/.exec(s);if(m)ok(m[0])});ch.on('exit',()=>no(Error('chrome exit '+s.slice(-300))))});
 const ws=new WebSocket(url);await new Promise((ok,no)=>{ws.onopen=ok;ws.onerror=no});
 let n=0;const wait=new Map();ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id&&wait.has(m.id)){const [ok,no]=wait.get(m.id);wait.delete(m.id);m.error?no(Error(m.error.message)):ok(m.result)}};
 const send=(method,params={},sessionId)=>new Promise((ok,no)=>{const id=++n;wait.set(id,[ok,no]);ws.send(JSON.stringify({id,method,params,sessionId}))});
 const target=async(o)=>{const {targetId}=await send('Target.createTarget',{url:'about:blank',...o});return targetId};
 return {send,target,version:(await send('Browser.getVersion')).product,
  ctx:async()=>(await send('Target.createBrowserContext')).browserContextId,
  drop:id=>send('Target.disposeBrowserContext',{browserContextId:id}).catch(()=>{}),
  async page(ctxId,src,arg,url,extra=''){
   const targetId=await target({browserContextId:ctxId,newWindow:true}),{sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
   await send('Page.enable',{},sessionId);await send('Page.addScriptToEvaluateOnNewDocument',{source:extra+';('+src+')('+JSON.stringify(arg)+')'},sessionId);
   await send('Page.navigate',{url},sessionId);
   const js=async x=>{const r=await send('Runtime.evaluate',{expression:x,returnByValue:true,awaitPromise:true},sessionId);if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value};
   let other;return {js,targetId,sessionId,send:(m,p)=>send(m,p,sessionId),
    async prep(){const {windowId}=await send('Browser.getWindowForTarget',{targetId});other=await target({browserContextId:ctxId,windowId});await send('Target.activateTarget',{targetId})},
    hide:()=>send('Target.activateTarget',{targetId:other}),show:()=>send('Target.activateTarget',{targetId})}},
  close(){return new Promise(r=>{ch.on('exit',()=>{try{fs.rmSync(dir,{recursive:true,force:true,maxRetries:5})}catch{}r()});ch.kill('SIGKILL')})}};
};
```

### qa.cjs

```js
'use strict';
// node qa.cjs <html> <h2|h1> <lanes> <out.json> [regexp]
const L=require('./lib.cjs'),C=require('./cdp.cjs'),fs=require('node:fs');const {wall,sleep,defer}=L;
const [,,HTML,PROTO,LANES,OUT,RE]=process.argv;const r1=x=>x==null?null:Math.round(x*10)/10;
const K={'200':{},'429':{status:429,h:{'retry-after':'130'}},'418':{status:418,h:{'retry-after':'130'}},'503l':{status:503,h:{'retry-after':'30'}},'503s':{status:503,h:{'retry-after':'5'}},'503t':{status:503,h:{'retry-after':'2'}},
 '429u':{status:429,h:{'retry-after':'130'},hidden:true},'403':{status:403},'nocors':{status:429,nocors:true},'net':{kill:true},'500':{status:500},'503n':{status:503},'503u':{status:503,h:{'retry-after':'30'},hidden:true},'503z':{status:503,h:{'retry-after':'0'}}};
const cases={},add=(n,f)=>cases[n]=f;
function mk(S,B){
 const X={S,B,rows:[],facts:{},V:[]};
 X.ok=(n,c,d)=>{X.rows.push({n,ok:!!c,...(c?{}:{d})});return !!c};X.fact=(n,v)=>{X.facts[n]=v};
 X.until=async(f,ms=5000,step=15)=>{const t=wall();for(;;){const v=await f();if(v)return v;if(wall()-t>ms)return null;await sleep(step)}};
 S.log.length=0;S.held=[];S.max=0;S.rk=null;S.gp=()=>null;
 S.plan=g=>{if(g.radar&&g.p==='klines'&&g.sym!=='BTCUSDT'){if(S.rk)return K[S.rk];const d=defer();S.held.push({g,go:k=>d.go(K[k])});return {gate:d}}return S.gp(g)};
 X.open=async(pid='a',tf=['5m','1m'])=>{
  if(!X.ctx)X.ctx=await B.ctx();
  if(!X.V.length){const a=Date.now()%6e4;S.off=5000-a;if(S.off<-3e4)S.off+=6e4}
  const p=await B.page(X.ctx,L.inject,pid,'file://'+HTML);
  const V={p,pid,js:p.js,ui:()=>p.js('__ui()'),act:a=>p.js('__act('+JSON.stringify(a)+')'),
   log:async()=>JSON.parse(await p.js('JSON.stringify(__L)')),
   seq:async s=>{for(const [d,a] of s){if(d)await sleep(d);if(a==='hide')await p.hide();else if(a==='show')await p.show();else await V.act(a)}},
   g:async(t1,t2=1e18)=>(await V.log()).f.filter(x=>x.who==='graph'&&x.t>t1&&x.t<=t2)};
  X.V.push(V);const live=()=>X.until(async()=>{try{const u=await V.ui();return u.price&&u.open?u:null}catch{return null}},8000);V.live=live;
  if(!await live())throw Error('нет живого старта');
  for(const f of tf){await V.act('tf:'+f);await sleep(30);if(!await X.until(async()=>{const u=await V.ui();return u.price&&u.head.includes(({'5m':'5 м','1m':'1 м','15m':'15 м'})[f])},4000))throw Error('нет '+f);await sleep(1050)}
  await p.prep();await sleep(120);if((await V.ui()).vis!=='visible')throw Error('не видна');
  if(!await live())throw Error('нет цены');return V};
 X.need=PROTO==='h1'?5:14;
 X.radar=async V=>{await V.act('run');if(!await X.until(async()=>S.held.length>=X.need&&(await V.log()).f.filter(x=>x.who==='radar'&&x.p==='klines'&&x.sym!=='BTCUSDT').length>=14,9000))throw Error('радар не дошёл до 14: '+S.held.length+' '+(await V.ui()).radar);};
 X.pend=async(V,how='btn')=>{await X.radar(V);if(how==='btn')V.t0=await V.act('run');else{V.t0=wall();await V.p.hide();await sleep(200);if(how==='hideq')await V.p.show();else if(how==='hide5')for(let i=0;i<4;i++){await V.p.show();await sleep(120);await V.p.hide();await sleep(120)}if(how==='hide5')await V.p.show()}return V.t0};
 X.rel=async(k,gap=0,n=1e9)=>{const q=S.held.splice(0,n);if(S.held.length===0)S.rk=k;for(const x of q){x.go(k);if(gap)await sleep(gap)}};
 X.done=V=>X.until(async()=>(await V.log()).f.filter(x=>x.who==='radar').every(x=>x.h),9000).then(async()=>Math.max(...(await V.log()).f.filter(x=>x.who==='radar').map(x=>x.h||0)));
 X.conc=l=>{const f=l.f.filter(x=>x.who==='graph'&&x.p==='klines');let m=0;for(const a of f)m=Math.max(m,f.filter(b=>b.t<=a.t&&(b.h||1e18)>a.t).length);return m};
 // Норма: один отложенный refresh после последнего статуса
 X.one=async(V,{sym='BTCUSDT',tf='1m',lim=1500,cyc=true,from=V.t0,wait0=true}={})=>{const e=await X.done(V);X.e=e;await sleep(2600);let l=await V.log();const G=l.f.filter(x=>x.who==='graph'&&x.t>from),inw=G.filter(x=>x.t<=e),k=G.filter(x=>x.t>e&&x.p==='klines'),u=await V.ui();
  X.fact('ожидание, мс',r1(e-V.t0));X.fact('refresh после последнего статуса, мс',k.map(x=>r1(x.t-e)));
  if(wait0)X.ok('0 dispatch графика во время ожидания',!inw.length,inw.map(x=>[x.p,r1(x.t-V.t0)]));
  X.ok('ровно один refresh ≤'+lim+' мс',k.length===1&&k[0].t-e<=lim,k.map(x=>[x.sym,x.tf,r1(x.t-e)]));
  X.ok('последний выбор',k.length>0&&k.every(x=>x.sym===sym&&x.tf===tf),k.map(x=>x.sym+x.tf));
  X.ok('график включён, живая цена',u.on&&!!u.price&&u.open&&u.price.startsWith(sym),{on:u.on,feed:u.feed,status:u.status});
  const D=l.d.filter(x=>x.t>=from&&x.t<=e);X.fact('надписи ожидания',[...new Set(D.map(x=>x.feed+' | '+x.status))].slice(0,4));
  X.ok('нет слов о запрете или сроке',D.every(x=>!/ограничени|HTTP|Пауза до|неизвест|отказ/i.test(x.status+x.feed)),D.map(x=>x.status));
  if(cyc){await sleep(9200);const c=(await V.g(e)).filter(x=>x.p==='klines');X.fact('цикл, мс',c.map(x=>r1(x.t-e)));X.ok('обычный цикл 10 с без нажатий',c.length===2&&c[1].t-c[0].t>9900&&c[1].t-c[0].t<11000,c.map(x=>r1(x.t-e)))}
  X.ok('не больше 1 klines графика в пути',X.conc(await V.log())<=1);X.err(await V.log())};
 X.err=l=>X.ok('нет ошибок JS',!l.err.length,l.err);
 X.zero=async(V,from,ms,name='0 dispatch и 0 GET графика')=>{const d=from+ms-wall();if(d>0)await sleep(d);const f=(await V.log()).f.filter(x=>x.t>from),ids=new Set(f.map(x=>x.id)),s=S.log.filter(g=>ids.has(g.id));return X.ok(name+' · '+r1((wall()-from)/1000)+' с',!f.length&&!s.length,{js:f.map(x=>[x.who,x.p,x.sym,x.tf,r1(x.t-from)]),srv:s.length})};
 X.hold=async(V,st)=>{const h=await X.until(async()=>{const h=(await V.log()).f.filter(x=>x.who==='radar'&&(st?x.s===st:x.h)&&x.h>=V.t0).map(x=>x.h);return h.length?Math.min(...h):null},9000,8);if(!h)throw Error('нет отказа '+st);
  return h};
 X.queued=async(V,h)=>{const l=await V.log(),by=new Map(l.f.map(x=>[x.id,x]));const q=S.log.filter(g=>g.t>h&&by.get(g.id)&&by.get(g.id).t<=h);X.fact('queued: GET после запрета, dispatch до него',q.length);X.fact('GET радара / dispatch радара',S.log.filter(g=>(g.id||'')[1]==='R').length+' / '+l.f.filter(x=>x.who==='radar').length)};
 X.push=[[100,'auto'],[250,'ref'],[250,'tf:15m'],[250,'run'],[250,'auto'],[250,'tf:1h'],[200,'ref']];
 X.start=async(V,name='явный старт живой')=>{const u0=await V.ui();const t=wall();if(!u0.on)await V.act('auto');const u=await X.until(async()=>{const u=await V.ui();return u.price&&u.open?u:null},3500);return X.ok(name,u,(await V.ui()).status)};
 return X}
// ---------- A
for(const [n,how] of [['btn','btn'],['hideq','hideq'],['hide5','hide5']])add('A-'+n+'-ref',async X=>{const V=await X.open();await X.pend(V,how);await sleep(300);if(how==='btn')await V.act('ref');await sleep(1000);await X.rel('200');await X.one(V)});
add('A-tick',async X=>{const V=await X.open();const k=(await V.g(0)).filter(x=>x.p==='klines').at(-1).h;await sleep(Math.max(0,k+6300-wall()));await X.pend(V);const w=k+10000-wall();X.fact('до такта, мс',r1(w));await sleep(w+900);const u=await V.ui();X.ok('такт попал в ожидание, график включён',u.on&&/жду статусы/.test(u.status),u);await X.rel('200');await X.one(V)});
add('A-notick',async X=>{const V=await X.open();const k=(await V.g(0)).filter(x=>x.p==='klines').at(-1).h;await X.pend(V);await sleep(700);await X.rel('200');await X.done(V);await sleep(Math.max(0,k+12500-wall()));const c=(await V.g(V.t0)).filter(x=>x.p==='klines');X.ok('такт по расписанию, один',c.length===1&&Math.abs(c[0].t-k-10000)<700,c.map(x=>r1(x.t-k)));X.ok('включён',(await V.ui()).on)});
add('A-clicks12',async X=>{const V=await X.open();await X.pend(V);for(let i=0;i<12;i++){await V.act('ref');await sleep(150)}await X.rel('200');await X.one(V)});
add('A-staggered',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await X.rel('200',330);await X.one(V)});
add('A-inflight-klines',async X=>{const V=await X.open();await X.radar(V);X.S.gp=g=>g.p==='klines'?{delay:900}:null;const t=await V.act('ref');await sleep(250);V.t0=await V.act('run');await sleep(2200);const l=await V.log(),a=l.f.filter(x=>x.who==='graph'&&x.t>=t&&x.p==='klines');const u=await V.ui();X.fact('в ожидании после 200 графика',{feed:u.feed,status:u.status});X.ok('начатый запрос не прерван и получил 200',a.length===1&&a[0].s===200&&!a[0].abort,a);const shown=l.d.some(d=>d.t>a[0]?.h&&d.price);X.fact('его данные показаны до конца ожидания',shown);await X.rel('200');const e=await X.done(V);await sleep(2600);const k=(await V.g(e)).filter(x=>x.p==='klines');X.ok('строгий критерий: начатый запрос завершается сам, повтора нет',shown&&!k.length,{показан:shown,повтор:k.map(x=>r1(x.t-e))});X.ok('не больше одного повтора, график живой',k.length<=1&&(await V.ui()).on&&!!(await V.ui()).price)});
add('A-inflight-time',async X=>{const V=await X.open();await X.radar(V);X.S.gp=g=>g.p==='time'?{delay:500}:null;await V.act('ref');await sleep(200);V.t0=await V.act('run');await sleep(1500);X.S.gp=()=>null;const w=await V.g(V.t0);X.ok('после time запрос klines не отправлен',!w.length,w);await X.rel('200');await X.one(V)});
add('A-firstphase',async X=>{const V=await X.open();const d=defer();X.S.gp=g=>g.radar&&(g.p==='exchangeInfo'||g.p==='time')?{gate:d}:null;await V.act('run');await sleep(400);V.t0=await V.act('run');await V.act('ref');await sleep(900);d.go({});await X.one(V)});
add('A-radar-again',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(500);await V.act('run');X.fact('радар при нажатии в ожидании',(await V.ui()).radar);await X.rel('200');await X.one(V,{cyc:false});await V.act('run');await sleep(300);const n=(await V.log()).f.length;await sleep(58000);const f=(await V.log()).f.slice(n);X.ok('второй проход радара отправлен',f.filter(x=>x.who==='radar').length>14,(await V.ui()).radar);X.ok('график живой',(await V.ui()).on)});
// ---------- B
const off=(n,s,view)=>add('B-'+n,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(250);await V.seq(s);await sleep(500);const a=await V.ui();const c0=await V.js("document.querySelector('#swCanvas').innerHTML");const t=wall();await X.rel('200');await X.zero(V,V.t0,wall()-V.t0+12000,'0 dispatch с начала ожидания');const b=await V.ui();X.ok('вид не изменён',a.feed===b.feed&&a.head===b.head&&a.on===b.on&&c0===await V.js("document.querySelector('#swCanvas').innerHTML"),[a,b]);X.ok('выбранное состояние',view(b),b);X.fact('экран',{feed:b.feed,status:b.status,head:b.head});if(!s.some(x=>x[1]==='hide')){if(n==='badsym')await V.act('sym:BTC');await X.start(V)}else{const h=wall();await V.p.show();await sleep(2500);const k=(await V.g(h)).filter(x=>x.p==='klines');X.ok('возврат: один refresh',k.length===1&&(await V.ui()).on,k.length)}X.err(await V.log())});
off('pause',[[0,'auto']],u=>!u.on);off('archive',[[0,'arc']],u=>!u.on&&/Архив/.test(u.feed));off('cache',[[0,'auto'],[100,'tf:5m']],u=>!u.on&&/Сохранённый снимок/.test(u.feed));
off('symbol-typed',[[0,'sym:ETH']],u=>!u.on&&/BTCUSDT/.test(u.head));off('hide',[[0,'hide']],u=>u.vis==='hidden');off('pause5',[[0,'auto'],[90,'auto'],[90,'auto'],[90,'auto'],[90,'auto']],u=>!u.on);off('archive-rapid',[[0,'auto'],[80,'auto'],[80,'arc'],[80,'auto'],[80,'arc']],u=>!u.on&&/Архив/.test(u.feed));off('tf-pause',[[0,'tf:15m'],[80,'tf:1h'],[80,'auto']],u=>!u.on);
off('badsym',[[0,'sym:@@'],[80,'auto']],u=>!u.on);
const on=(n,s,o)=>add('B-'+n,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(250);await V.seq(s);await sleep(400);await X.rel('200');await X.one(V,{lim:1800,...o})});
on('tf',[[0,'tf:15m']],{tf:'15m'});on('tf-rapid',[[0,'tf:5m'],[60,'tf:15m'],[60,'tf:4h'],[60,'tf:1h']],{tf:'1h'});on('symbol-auto',[[0,'sym:ETH'],[80,'auto']],{sym:'ETHUSDT'});on('symbol-twice',[[0,'sym:ETH'],[80,'auto'],[80,'sym:BTC'],[80,'auto'],[80,'sym:ETH'],[80,'auto']],{sym:'ETHUSDT'});
on('pause-auto',[[0,'auto'],[120,'auto']],{});on('archive-auto',[[0,'arc'],[120,'auto']],{});on('hide-show',[[0,'hide'],[400,'show']],{});on('hide-show-tf',[[0,'tf:15m'],[50,'hide'],[300,'show'],[50,'hide'],[200,'show']],{tf:'15m'});
on('tf-then-refresh',[[0,'tf:15m'],[300,'ref']],{tf:'15m'});on('tf-pause-auto',[[0,'tf:15m'],[300,'auto'],[200,'auto']],{tf:'15m'});
add('B-oneshot',async X=>{const V=await X.open();await V.act('auto');await sleep(1100);await X.pend(V);await V.seq([[0,'sym:ETH'],[50,'enter']]);await sleep(500);X.fact('разовый снимок в ожидании',(await V.ui()).status);await X.rel('200');await X.zero(V,V.t0,wall()-V.t0+6000);const u=await V.ui();X.fact('через 6 с после 200',{feed:u.feed,status:u.status});X.ok('статус не обещает ожидание после снятия',!/жду статусы/.test(u.status),u.status);const t=wall();await V.act('ref');await sleep(1500);const k=(await V.g(t)).filter(x=>x.p==='klines');X.ok('повторное «Обновить» сразу грузит ETH',k.length===1&&k[0].sym==='ETHUSDT',k)});
add('B-base-tf-refresh',async X=>{const V=await X.open();X.S.gp=g=>g.p==='klines'?{delay:900}:null;V.t0=wall();await V.seq([[0,'tf:15m'],[1050,'ref']]);X.S.gp=()=>null;await sleep(4000);const k=(await V.g(V.t0)).filter(x=>x.p==='klines');X.fact('без радара, медленный ответ: запросы',k.map(x=>[x.tf,r1(x.t-V.t0),x.s]));X.fact('итог',(await V.ui()).head)});
const rnd=s=>()=>(s=Math.imul(s^s>>>15,2246822519)+0x6D2B79F5|0,((s^s>>>13)>>>0)/4294967296);
for(let sd=1;sd<=12;sd++)add('B-rand'+sd,async X=>{const V=await X.open(),R=rnd(sd*7919),pick=a=>a[Math.floor(R()*a.length)];for(let i=0;i<5;i++)R();await X.pend(V);await V.act('ref');const s=[];let vis=true;for(let i=0;i<14;i++){let a=pick(['auto','auto','arc','tf:5m','tf:15m','tf:1h','ref','sym:ETH','sym:BTC','enter','hide','show','auto']);if(a==='hide'&&!vis||a==='show'&&vis)a='auto';if(a==='hide')vis=false;if(a==='show')vis=true;s.push([Math.floor(20+R()*230),a])}await V.seq(s);await sleep(60);const u=await V.ui(),want=u.on&&u.vis==='visible',sym=(await V.js("document.querySelector('#swSymbol').value"))==='ETH'?'ETHUSDT':'BTCUSDT';X.fact('последовательность',s.map(x=>x.join(' ')).join(', '));X.fact('перед ответом',{on:u.on,vis:u.vis,feed:u.feed});const inw=await V.g(V.t0);X.ok('0 dispatch в ожидании',!inw.length,inw);await X.rel('200');const e=await X.done(V);await sleep(5000);const k=(await V.g(V.t0)).filter(x=>x.p==='klines');X.ok(want?'один refresh последней монеты':'0 dispatch, прежнее намерение не ожило',want?k.length===1&&k[0].sym===sym&&k[0].t-e<2300:!k.length&&!(await V.g(V.t0)).length,k.map(x=>[x.sym,x.tf,r1(x.t-e)]));X.fact('refresh',k.map(x=>[x.sym,x.tf,r1(x.t-e)]));const z=await V.ui();X.ok('включён как до ответа',z.on===u.on,z);X.ok('не больше 1 klines в пути',X.conc(await V.log())<=1);X.err(await V.log())});
// ---------- C
const word={'403':/неизвестен или доступ/,'nocors':/неизвестен или доступ/,'net':/неизвестен или доступ/,'429u':/неизвестен/};
const st={'429':429,'418':418,'503l':503,'503s':503,'503t':503,'429u':429,'403':403,nocors:'TypeError',net:'TypeError'};
for(const k of ['429','418','503l','429u','403','nocors','net'])for(const w of ['wait','stop'])add('C-'+w+'-'+k,async X=>{const V=await X.open();await X.pend(V);if(w==='wait')await V.act('ref');await sleep(900);await X.rel(k,20);const h=await X.hold(V,st[k]);await sleep(150);const u=await V.ui();X.ok('график остановлен, цены нет',!u.on&&!u.price&&!u.open,u);X.ok('причина или срок в статусе',(word[k]||/Пауза до/).test(u.status),u.status);X.fact('статус',u.status);await V.seq(X.push);await X.zero(V,h,14000,'0 новых dispatch и GET после отказа, с нажатиями');await X.queued(V,h);await V.act('arc');X.ok('архив открывается',/Архив/.test((await V.ui()).feed));X.err(await V.log())});
add('C-wait-timeout',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');const h=await X.hold(V,'AbortError');await sleep(200);const u=await V.ui();X.ok('закрыт, причина названа',!u.on&&/неизвестен или доступ/.test(u.status),u);await V.seq(X.push);await X.rel('200');await X.zero(V,h,14000,'0 новых dispatch, поздние 200 не открывают');X.fact('от остановки до тайм-аута, мс',r1(h-V.t0))});
for(const [n,seq] of [['429first',['429','200']],['429last',['200','429']],['403mid',['200','403','200']],['net-one',['200','net','200']]])for(const w of [1])add('C-mix-'+n,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(300);if(seq.length===2){if(seq[0]==='200'){await X.rel('200',60,X.need-1);await sleep(500);await X.rel('429')}else{await X.rel('429',0,1);await sleep(400);await V.seq([[0,'auto'],[200,'ref']]);await X.rel('200',100)}}else{await X.rel('200',50,4);await X.rel(seq[1],0,1);await sleep(300);await X.rel('200',80)}const h=await X.hold(V,seq.includes('429')?429:seq[1]==='403'?403:'TypeError');await X.done(V);await sleep(200);X.ok('остановлен',!(await V.ui()).on,await V.ui());await V.seq(X.push);await X.zero(V,h,13000,'0 новых dispatch');await X.queued(V,h);X.fact('dispatch графика до отказа',(await V.g(V.t0,h)).map(x=>[x.p,r1(x.t-h)]));X.err(await V.log())});
for(const [k,S] of [['503s',5],['503l',30],['429',130],['418',130]])add('C-full-'+k,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(600);await X.rel(k);const h=await X.hold(V,st[k]);const srv=Math.max(...X.S.log.filter(g=>g.status===K[k].status).map(g=>g.head));for(let i=0;wall()<h+S*1000-2500;i++){await V.act(['ref','auto','run','tf:15m'][i%4]);await sleep(S>20?2500:700)}await X.zero(V,h,S*1000-60,'0 dispatch весь срок '+S+' с, с нажатиями');if((await V.ui()).on)await V.act('auto');await X.zero(V,h,S*1000+12500,'после срока само не возобновилось');const t=wall();await X.start(V);const f=(await V.g(h))[0];X.ok('первый dispatch не раньше срока сервера',f&&f.t>=srv+S*1000,f&&r1(f.t-srv))});
add('C-peer429',async X=>{const V=await X.open();const W=await X.open('b',[]);await X.pend(V);await V.act('ref');await sleep(300);X.S.gp=g=>(g.id||'')[0]==='b'?K['429']:null;await W.act('ref');const h=await X.until(async()=>(await W.log()).f.find(x=>x.s===429)?.h);await sleep(200);const u=await V.ui();X.ok('вкладка с ожиданием закрыта, срок виден',!u.on&&/Пауза до/.test(u.status),u);X.S.gp=()=>null;await X.rel('200');await V.seq(X.push);const f=(await V.log()).f.filter(x=>x.t>h);X.fact('dispatch между 429 соседа и событием, мс',f.map(x=>r1(x.t-h)));await X.zero(V,h,14000,'поздние 200 не снимают запрет соседа')});
add('C-peer503short',async X=>{const V=await X.open();const W=await X.open('b',[]);await X.pend(V);await V.act('ref');await sleep(200);X.S.gp=g=>(g.id||'')[0]==='b'?K['503t']:null;await W.act('ref');const h=await X.until(async()=>(await W.log()).f.find(x=>x.s===503)?.h);await W.act('auto');X.S.gp=()=>null;await sleep(200);X.ok('закрыта',!(await V.ui()).on);await sleep(2300);await V.seq([[0,'auto'],[200,'ref']]);await X.zero(V,h,wall()-h,'срок прошёл, статусы ещё ждём: 0 dispatch');await X.rel('200');await X.zero(V,h,wall()-h+8000,'нет тихого возобновления');await X.start(V)});
add('C-own503short',async X=>{const V=await X.open();await X.radar(V);X.S.gp=g=>g.p==='klines'?{...K['503t'],delay:400}:null;const t=await V.act('ref');await sleep(100);V.t0=await V.act('run');const h=await X.until(async()=>(await V.log()).f.find(x=>x.who==='graph'&&x.s===503)?.h);X.S.gp=()=>null;await sleep(3000);await X.rel('200');await V.seq([[100,'ref'],[200,'tf:15m'],[200,'run']]);if((await V.log()).f.some(x=>x.who==='radar'&&x.t>h))X.fact('радар запущен',1);const g=async()=>(await V.g(h));await sleep(Math.max(0,h+19700-wall()));X.ok('0 dispatch графика до 20 с',!(await g()).length,(await g()).map(x=>r1(x.t-h)));await sleep(2500);X.fact('автовозврат, мс',(await g()).map(x=>r1(x.t-h)));X.fact('экран',await V.ui())});
// поздние 5xx без срока
for(const k of ['500','503n','503u','503z'])for(const w of ['wait','stop'])add('C5-'+w+'-'+k,async X=>{const V=await X.open();await X.pend(V);if(w==='wait')await V.act('ref');await sleep(700);await X.rel(k,10);const e=await X.done(V);await sleep(250);const u=await V.ui();X.fact('экран',{on:u.on,feed:u.feed,status:u.status,radar:u.radar});X.fact('dispatch до 5xx',(await V.g(V.t0,e)).length);const g0=(await V.g(e)).length;await V.seq([[100,'ref'],[300,'tf:15m'],[300,'ref']]);await sleep(Math.max(0,e+19000-wall()));const a=await V.g(e);X.fact('dispatch графика до 19 с, мс',a.map(x=>r1(x.t-e)));X.ok('местные 20 с действуют',!a.length,a.length);const u2=await V.ui();X.ok('нет общей паузы',!/Пауза до|неизвест/.test(u2.status+u2.radar),[u2.status,u2.radar]);await sleep(Math.max(0,e+23500-wall()));const b=await V.g(e);X.ok('после 20 с график сам продолжает (не выключен)',b.length>0&&(await V.ui()).on,{on:(await V.ui()).on,feed:(await V.ui()).feed,status:(await V.ui()).status});if(!(await V.ui()).on){await X.start(V)}X.err(await V.log())});
add('C5-one-of-14',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await X.rel('200',40,6);await X.rel('500',0,1);await X.rel('200',60);const e=await X.done(V);await sleep(23500);const g=await V.g(V.t0),u=await V.ui();X.fact('dispatch, мс',g.map(x=>r1(x.t-e)));X.fact('экран',{on:u.on,feed:u.feed,status:u.status});X.ok('после 20 с график сам продолжает (не выключен)',u.on&&g.length>0,u.feed)});
add('C5-archive',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await V.act('arc');const a=await V.ui();await X.rel('500');const e=await X.done(V);await sleep(1000);const b=await V.ui();X.ok('архив не изменён',a.feed===b.feed&&a.status===b.status&&a.head===b.head,[a,b]);await V.act('auto');await X.zero(V,V.t0,wall()-V.t0+3000,'местная пауза после 500')});
for(const k of ['200','500','503z'])for(const w of ['clicks','hide'])add('C5-own500-'+k+'-'+w,async X=>{const V=await X.open();await X.radar(V);let n=0;X.S.gp=g=>!g.radar&&g.p==='klines'&&!n++?{...K['500'],delay:300}:null;await V.act('ref');await sleep(100);V.t0=await V.act('run');const h=await X.until(async()=>(await V.log()).f.find(x=>x.who==='graph'&&x.s===500)?.h);if(!h)throw Error('нет 500');await V.act('ref');await sleep(1200);await X.rel(k);const e=await X.done(V);await V.seq(w==='clicks'?[[100,'ref'],[300,'tf:15m'],[300,'auto'],[200,'auto'],[1000,'ref']]:[[100,'hide'],[300,'show'],[300,'hide'],[300,'show']]);await sleep(Math.max(0,h+19700-wall()));const a=await V.g(h);X.ok('местные 20 с не обойдены',!a.length,a.map(x=>r1(x.t-h)));const lim=k==='200'?h:e;await sleep(Math.max(0,lim+23500-wall()));const b=await V.g(h),u=await V.ui();X.fact('первый dispatch, мс от своего 500 / от позднего ответа',b[0]&&[r1(b[0].t-h),r1(b[0].t-e)]);X.fact('экран',{on:u.on,feed:u.feed,status:u.status});X.ok('сам вернулся',u.on&&!!u.price&&b.length>0,{on:u.on,feed:u.feed})});
// ---------- D
const flt=(n,m,k,{once=false,pre=[],post=[]}={})=>add('D-'+n+'-'+k,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(300);await V.seq(pre);await V.js('window.__fault='+JSON.stringify({m,once}));const tf=wall();await sleep(250);await V.seq(post);await sleep(250);await X.rel(k,15);const e=await X.done(V);await sleep(250);const l=await V.log(),u=await V.ui();const s=l.st[0];X.fact('отказ Storage вызван',s?[s[1],r1(s[0]-tf)]:null);X.fact('экран',{on:u.on,feed:u.feed,status:u.status,warn:u.warn});
 if(!s){X.ok('отказ не вызван: поздний 200, обычное продолжение',k==='200');const g=await V.g(e);X.fact('dispatch графика',g.length);await V.js('window.__fault=null');return}
 X.ok('график остановлен',!u.on&&!u.price,u.feed);X.ok('предупреждение видно',!!u.warn,u.warn);await V.js('window.__fault=null');await V.seq(X.push);await X.zero(V,Math.max(s[0],k==='200'?0:0),wall()-s[0]+8000,'0 dispatch после отказа, хранилище исправно, поздний '+k);X.ok('предупреждение не исчезло',!!(await V.ui()).warn);await V.act('arc');X.ok('архив открывается',/Архив/.test((await V.ui()).feed));X.err(await V.log())});
for(const k of ['200','429']){flt('get',['get'],k);flt('get-once',['get'],k,{once:true});flt('set',['set'],k)}
flt('set-once',['set'],'429',{once:true});flt('noop',['noop'],'429');flt('mismatch',['mismatch'],'429');flt('set',['set'],'429u');flt('set',['set'],'503s');flt('all',['get','set','rm'],'429');
flt('get-pause',['get'],'200',{post:[[0,'auto']]});flt('get-pause-auto',['get'],'429',{post:[[0,'auto'],[60,'auto']]});flt('pause-get-auto',['get'],'200',{pre:[[0,'auto']],post:[[0,'auto']]});flt('pause-set',['set'],'429',{pre:[[0,'auto']]});flt('archive-set',['set'],'429',{pre:[[0,'arc']]});
add('D-paused-unseen',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await V.act('auto');await V.js("window.__fault={m:['get']}");await sleep(300);await X.rel('200');await X.done(V);await sleep(500);const l=await V.log();X.fact('вызовов с отказом до включения',l.st.length);const t=wall();await V.act('auto');await sleep(800);const u=await V.ui();X.ok('включение при отказе чтения закрыто',!(await V.g(t)).length&&!u.on&&!!u.warn,u);await V.js('window.__fault=null');await V.act('auto');await X.zero(V,t,5000,'после восстановления 0 dispatch')});
add('D-quota-429',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');const q=await V.js("(()=>{let n=1<<20,i=0;while(n){try{localStorage.setItem('fill'+i++,'x'.repeat(n))}catch{n>>=1}}try{localStorage.setItem('enot-radar-pause-v1:9','123456789');return 'место есть'}catch(e){return e.name}})()");X.fact('хранилище',q);await sleep(300);X.ok('ожидание продолжается: чтение исправно',(await V.ui()).on);await X.rel('429');const h=await X.hold(V,429);await sleep(200);const u=await V.ui();X.ok('закрыт, предупреждение',!u.on&&!!u.warn,u);await V.js('localStorage.clear()');await V.seq(X.push);await X.zero(V,h,12000)});
add('D-peer-readfault',async X=>{const V=await X.open();const W=await X.open('b',[]);await X.pend(V);await V.act('ref');await V.act('auto');await V.js("window.__fault={m:['get'],once:true}");X.S.gp=g=>(g.id||'')[0]==='b'?K['429']:null;await W.act('ref');await sleep(700);X.S.gp=()=>null;const l=await V.log(),u=await V.ui();X.fact('отказ при событии storage',l.st.length);X.ok('предупреждение есть',!!u.warn,u);const t=wall();await X.rel('200');await V.seq([[300,'auto'],[200,'ref']]);await X.zero(V,t,8000)});
for(const id of ['swStatus','swFeed','msg'])add('D-notify-'+id,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(300);await V.js("(()=>{const e=document.getElementById('"+id+"'),d=Object.getOwnPropertyDescriptor(Node.prototype,'textContent');let n=0;window.__exc=0;Object.defineProperty(e,'textContent',{configurable:true,get(){return d.get.call(this)},set(v){if(/Пауза до|общая пауза/.test(v)&&!n++){window.__exc++;throw Error('сбой уведомления')}d.set.call(this,v)}})})()");await X.rel('429');const h=await X.hold(V,429);await sleep(1500);X.fact('исключений',await V.js('__exc'));const u=await V.ui();X.fact('через 1,5 с',{on:u.on,feed:u.feed,status:u.status,radar:u.radar});X.ok('отказ не скрыт: срок виден хотя бы в одном месте',/Пауза до/.test(u.status+u.radar),u);X.ok('цены нет',!u.price);await V.seq(X.push);await X.zero(V,h,13000)});
// ---------- добавлено после первого полного прогона
for(const a of ['auto','arc','hide'])for(const d of [-60,-20,10,40,70,100,130])add('R-'+a+d,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(400);const go=async()=>{if(a==='hide')await V.p.hide();else await V.act(a)};if(d<0){await go();await sleep(-d);await X.rel('200')}else{await X.rel('200');await sleep(d);await go()}await X.done(V);await sleep(60);const l=await V.log(),t=a==='hide'?l.a.findLast(x=>x[1]==='vis:hidden')[0]:l.a.findLast(x=>x[1]===a)[0];X.fact('успело уйти до действия',(await V.g(V.t0,t)).map(x=>x.p));await X.zero(V,t,11000,'0 dispatch после действия');X.ok('не больше 1 klines',X.conc(await V.log())<=1)});
add('A-old-hold',async X=>{const V=await X.open();const W=await X.open('b',[]);X.S.gp=g=>(g.id||'')[0]==='b'?K['503t']:null;await W.act('ref');await sleep(400);X.S.gp=()=>null;await W.act('auto');X.ok('короткий запрет соседа закрыл график',!(await V.ui()).on);await sleep(2300);await X.start(V);await sleep(1100);await X.pend(V);await V.act('ref');await sleep(800);await X.rel('200');await X.one(V)});
add('C5-one-503z',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await X.rel('200',40,6);await X.rel('503z',0,1);await X.rel('200',60);const e=await X.done(V);await sleep(23500);const g=await V.g(V.t0),u=await V.ui();X.fact('dispatch, мс',g.map(x=>r1(x.t-e)));X.fact('экран',{on:u.on,feed:u.feed,status:u.status});X.ok('после 20 с график сам продолжает (не выключен)',u.on&&g.length>0,u.feed)});
add('C5-storm',async X=>{const V=await X.open();const t=wall();X.S.rk='500';await V.act('run');await X.until(async()=>/Много ошибок/.test((await V.ui()).radar),9000);const s=wall();await sleep(400);const u=await V.ui();X.fact('экран',{on:u.on,feed:u.feed,status:u.status,radar:u.radar});X.fact('ответов 500 радару',(await V.log()).f.filter(x=>x.who==='radar'&&x.s===500).length);X.fact('поздних после отмены',(await V.log()).f.filter(x=>x.who==='radar'&&x.s===500).length);await sleep(23500);X.ok('остановка радара по 500 не выключает график навсегда',(await V.ui()).on,(await V.ui()).feed)});
for(const [n,s] of [['ref',[[0,'tf:15m'],[300,'ref']]],['pause',[[0,'tf:15m'],[300,'auto'],[200,'auto']]]])add('N-base-'+n,async X=>{const V=await X.open();X.S.gp=g=>g.p==='klines'?{delay:900}:null;V.t0=wall();await V.seq(s);await sleep(500);X.S.gp=()=>null;await sleep(3000);const k=(await V.g(V.t0)).filter(x=>x.p==='klines');X.fact('без радара, klines',k.map(x=>[x.tf,r1(x.t-V.t0),x.s]));X.ok('последний выбор 15m',/15 м/.test((await V.ui()).head),(await V.ui()).head)});
for(const k of ['200','429'])add('E-graph-queued-'+k,async X=>{const V=await X.open();await X.radar(V);await V.act('ref');await sleep(200);V.t0=await V.act('run');await sleep(900);await X.rel(k);if(k==='200'){await X.done(V);await sleep(2500);X.ok('график живой',(await V.ui()).on&&!!(await V.ui()).price,await V.ui());const g=(await V.g(V.t0-300)).map(x=>[x.p,r1(x.t-V.t0),r1(x.h-V.t0),x.s]);X.fact('запросы графика',g);return}const h=await X.hold(V,429);await V.seq(X.push);await X.zero(V,h,12000);await X.queued(V,h);const l=await V.log(),q=new Map(l.f.map(x=>[x.id,x]));X.fact('GET графика после запрета, dispatch раньше',X.S.log.filter(g=>g.t>h&&(g.id||'')[1]==='G').map(g=>[g.p,r1(g.t-h),r1(q.get(g.id).t-h)]))});
(async()=>{
 const re=new RegExp(RE||'.'),q=Object.keys(cases).filter(n=>re.test(n)),out={};q.sort((a,b)=>/full-4|again/.test(b)-/full-4|again/.test(a));let done=0;
 await Promise.all(Array.from({length:+LANES},async()=>{const S=await L.server(PROTO);let B=await C(S.port);
  while(q.length){const n=q.shift(),X=mk(S,B),t=Date.now();let err=null;
   try{await Promise.race([cases[n](X),sleep(220000).then(()=>{throw Error('превышено время случая')})])}catch(e){err=e.message}
   const bad=X.rows.filter(r=>!r.ok);out[n]={start:new Date(t).toISOString(),s:Math.round((Date.now()-t)/1000),pass:X.rows.length-bad.length,fail:bad.length,err,bad,rows:X.rows.map(r=>(r.ok?'+ ':'- ')+r.n),facts:X.facts};
   for(const h of S.held)h.go('200');S.rk='200';await B.drop(X.ctx);await sleep(100);
   console.log((err?'ERR ':bad.length?'FAIL':'ok  ')+' '+n+' '+out[n].pass+'/'+X.rows.length+(err?' '+err:'')+(bad.length?' '+JSON.stringify(bad).slice(0,420):''));fs.writeFileSync(OUT,JSON.stringify(out,null,1))}
  await B.close();S.s.close()}));
 const v=Object.values(out);console.log('случаев',v.length,'PASS',v.reduce((a,x)=>a+x.pass,0),'FAIL',v.reduce((a,x)=>a+x.fail,0),'ERR',v.filter(x=>x.err).length);process.exit()})();
```
