# HQ-PILOT-HTTP-OBSERVE-QA · ответ

ID: HQ-PILOT-HTTP-OBSERVE-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1195](https://github.com/myenotshop/Crypto/pull/1195)

Для Стаса — если биржа просит остановиться, график теперь узнаёт об этом с первого же ответа, даже когда «Обновить» нажимают без остановки. Раньше за 6 секунд уходило до 11 запросов, теперь 2. Старая цена исчезает сразу, архив и сохранённые свечи доступны. Осталась одна неточная надпись: после второго, более долгого запрета график показывает старый срок, хотя запросов всё равно не шлёт. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `820c292b7f6f5989d11c5f5085dcbb37096f6674` |
| Кандидат F | `53fa1b46a81a47b8f2829cfb150710dce9bfe1af`, чистая рабочая копия; 107/107 файлов `screener/radar` совпали с Git blobs |
| HTML F | сборка `chart-fixture1160.cjs`, SHA256 `1e887d1897b6dad0e826ef0b6239076db16ffbc48386bb17bfa3b90d2664db09`, совпал с заданным |
| Контроль E, D | `f639999aea7726708ef02e0d7d9c2da9e85064a0`, `668abb7d7c9eb8688104716ce89711be6d558d4d`; HTML совпали с SHA прежних ответов |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux |

## Вывод

Критерии ASK на F выполнены: К5, К6, К7 вперёд, остановка в одном документе.

| Набор на F | Случаев | PASS | FAIL |
|---|---|---|---|
| Новый, `ob.cjs` | 82 | 403 | 6 |
| Регрессия E, `sd.cjs` с поправкой на новый контракт | 68 | 387 | 0 |

Все 6 FAIL — одно расхождение К9 в шести вариантах. Эту проверку я добавила сверх критериев. Решение о приёмке за Людочкой. К4, К8 и обратный К7 не проверялись и остаются открытыми.

**К9 · в статусе графика остаётся старый срок · малое, новое в F.** Радар получает `503`, `Retry-After: 5`, график останавливается и пишет «Пауза до 04:48:45». Через 0,4 с приходит `429`, `Retry-After: 130` на уже отправленный запрос графика. Поле радара показывает новый срок 04:50:50, статус графика — прежний 04:48:45, и после его истечения надпись остаётся.

- Запросов это не добавляет: до 127-й секунды 0 GET. Первое же нажатие «Обновить» показывает верный срок.
- Причина в коде: `onGraphPause` выходит раньше, чем обновит статус, если график уже остановлен.
- То же при втором `503` на 30 с, при истёкшей короткой паузе и при запрещённом хранилище.

**Цена решения, не FAIL.** Если заменённый запрос не ответил за 7 с, график останавливается до перезагрузки страницы, даже когда новый поток уже показывал живую цену. Так требует ASK. Но такой же тайм-аут текущего, не заменённого запроса даёт обычный повтор через 20 с. На медленной связи достаточно одного лишнего нажатия. Перезагрузка снимает запрет и сразу шлёт 2 GET.

## К5 · непрерывные нажатия 6 с

Сервер отвечает отказом на каждый запрос. Заголовок `Retry-After`: видимый `130` (для 503 `30`), неизвестный `abc`, отправленный, но не открытый через CORS.

| Нажатия / ответ | GET на F, все 9 сочетаний | Первый видимый отказ, F | GET на E | Первый видимый отказ, E |
|---|---|---|---|---|
| 100 / 150 мс | **2** | 156–161 мс | 11 (429 и 503 без срока) | 6,16 с |
| 300 / 400 мс | **2** | 407–422 мс | 9 (429) | не увиден за 6,5 с |

D в случае 429, 100/150: 11 GET, отказ виден через 6,16 с.

- После первого видимого отказа 0 новых GET. Второй запрос был отправлен раньше отказа, его статус тоже увиден.
- Ни один запрос не прерван до заголовков. Одновременно не больше 2, это совпало на странице и на сервере.
- От отказа до исчезновения цены в DOM: медиана 1,2 мс, максимум 4,6 мс, 36 замеров. Закрытые свечи прежние.
- До срока три серии действий («Обновить», интервалы, ETH, «Пауза» и «Включить рынок»): 0 GET. Неизвестный срок: 0 GET за 122 с, затем не проверяла.
- 503 с закрытым заголовком: следующий GET не раньше 20,0 с от последнего отказа. После срока 30 и 130 с явный старт вернул живую цену.
- 12 случаев из 24 выполнены дважды, число GET совпало. Первый прогон был до последних правок стенда, которые К5 не затрагивают, повтор — на приложенной версии.

| Другие серии, 429 `130` | GET |
|---|---|
| Рынок выключен, разовые снимки | 2 |
| Интервалы и пары вперемешку | 2 |
| 40 настоящих щелчков мыши | 2 |
| Отказ только на `klines` | 4: `time` и `klines` дважды |
| Сначала 200, отказ с 3-й секунды, 100/150 и 300/400 | 8 и 6, из них после первого отказанного запроса 1 |

### Протокол запросов

Мс от первого нажатия, часы страницы. Все запросы — `time`, 429 `130`.

| Кандидат, ритм | Отправка | Заголовки | Прерывание | Тело |
|---|---|---|---|---|
| F, 100/150 | 4,4 | 429 на 157,9 | нет | отменено на 158,0 |
| | 100,3 | 429 на 254,0 | нет | отменено на 254,0 |
| F, 300/400 | 3,6 | 429 на 408,3 | нет | отменено на 408,5 |
| | 301,7 | 429 на 714,6 | нет | отменено на 714,6 |
| E, 100/150, первые два из 11 | 6,8 | не получены | 100,9 | — |
| | 101,1 | не получены | 200,8 | — |

DOM на F остановлен через 1,0 мс (100/150) и 3,2 мс (300/400) после первого 429.

## К7 вперёд

| Радар → график | F | Итог |
|---|---|---|
| 503 `5`, через 0,4 с 429 `130` | второй отказ увиден, записей паузы 2, до 127 с 0 GET графика и радара | PASS, кроме К9 |
| 503 `5`, затем 503 `30` | то же до 27 с | PASS, кроме К9 |
| 503 `1` истёк, 429 `130` через 2,8 с, нажатий нет | между отказами 0 GET, после 429 0 GET | PASS, кроме К9 |
| То же, старт на 1,5 с | 2 GET до прихода 429, затем 0 | PASS |
| 503 `5`, затем обрыв запроса графика | после 5 с 0 GET, статус неизвестен | PASS |

Первые четыре строки проверены с доступным и запрещённым `localStorage`. График останавливался за 0,8–1,2 мс, не дожидаясь своего ответа. После длинного срока явный старт дал живую цену. На E в первом случае запрос прерван, и 429 не увиден.

## Поздний исход заменённого запроса

Четыре состояния: новый поток уже живой, явная пауза, открытый архив, скрытая вкладка.

| Исход | Измерено | Итог |
|---|---|---|
| Тайм-аут, обрыв, 429 без CORS | живой поток остановлен, архив и пауза на экране не тронуты; ручные действия сразу и через 12 с: 0 GET; кэш и архив открываются | PASS, 12 случаев |
| 429 `130` | пауза записана во всех четырёх состояниях, 0 GET до 127 с | PASS |
| 429 `130`, радар загружается | радар тоже остановлен | PASS |
| 200 | тело отменено, свечи со сдвигом +50 на экран не попали, цикл прежний | PASS, 8 случаев |
| 503 с закрытым заголовком, 503 `0`, 500 | местная пауза 20 с, сам не возобновился | PASS |
| 503 `5` | общая пауза 5 с, местных 20 с нет | PASS, граница |
| 403 | остановлен, 0 GET за 25 с | PASS |

- Тайм-аут: 7,0 с, в скрытой вкладке 7,95 с.
- Поздний 503 без срока выключает рынок. Такой же отказ текущему запросу сохраняет собственный повтор через 20 с. Четыре видимых 503 `5` подряд дают 20 / 40 / 80 с и остановку, как в E.
- Гонка свежих свечей нового цикла с поздним 429 и 503, 80 шагов: 69 раз цена успела появиться до отказа, 11 раз нет. После отказа цены нет, 0 GET.

## Последний выбор, пауза, скрытие, К6

| Случай | Измерено | Итог |
|---|---|---|
| Ответы 200 через 3 с, 28 смен интервала | одновременно 2, третий цикл после освобождения места, показан последний выбор 4h; устаревшие интервалы в кэш не записаны | PASS |
| Пауза или скрытие при двух запросах в пути и ожидающем выборе | всего 2 GET, оба статуса увидены; после 200 явный старт или возврат даёт один цикл, после 429 0 GET | PASS |
| К6: 5m из кэша во время ожидания | «Сохранённый снимок Binance · автообновление выключено», 0 GET за 4 с | PASS; на D и E надпись о паузе осталась |
| К6: кэш при выключенном рынке и во время паузы 429 | та же подпись, 0 GET, цены нет | PASS |

## Где ограничение не действует

120 нажатий за 6 с, шаг 50 мс.

| Ответы | GET на F | Максимум за 1 с |
|---|---|---|
| быстрые, цикл завершается до следующего нажатия | **240** | 42 |
| первый `klines` держит 429 пять секунд, остальные быстрые | **200–202** до отказа, 0 после | 42 |
| `time` 2,5 с | 6 (на E 12) | 2 |
| `klines` 2,5 с | 12 | 4 |

1. **Два места ограничивают одновременность, а не частоту.** Пока один отказ в пути, быстрые циклы продолжаются. Глобального ограничения ASK не обещал.
2. **Перезагрузка** прерывает запросы. 8 перезагрузок, каждая раньше 429: 8 GET, записей паузы 0.
3. **Chrome сам повторяет GET** после обрыва на повторно используемом соединении: сервер получил 1–2 лишних запроса, JS видел один. Число вызовов `fetch` не равно числу запросов на сервере.

## Регрессия E на F

Прежние 68 случаев, доступный и запрещённый `localStorage`. Изменены четыре проверки, где E прерывал запрос, а F ждёт статус, и одна из них дополнена условием «статус 200 увиден». Отказ → остановка другого потребителя: медиана 1,1 мс, максимум 1,6 мс, 32 замера. Гонка 120 шагов: 29 обновлений до отказа, 91 отмена, 0 нарушений. Собственный 503, архив, кэш и загрузка радара без отличий.

## Ошибки стенда, которые я исправила

- Скрытие вкладки иногда опережало отправку `klines`; тайм-аут скрытой вкладки проверялся до его срока.
- После обрыва повтор браузера получал 200, и случай не проверял обрыв.
- Срок в К7 отсчитывался не от последнего 429.
- «Сам не возобновился» проверялось после моего же нажатия «Включить рынок».

Эти случаи выполнены заново. Их прежние PASS и FAIL в итог не вошли. На E и D те же проверки дают FAIL там, где ожидается отличие, то есть стенд различает версии.

**Независимость.** Код F и итог №1194 с выводами Людочки по К7 и К8 я читала до составления случаев. `chart-http-observe1189.cjs` открыла после фиксации случаев и результатов, не запускала.

## NOT RUN

Живой Binance, код 451, К4 и другие вкладки, К8, обратный К7, Windows, обычное окно Chrome, телефон, HTTP/2, сон компьютера, перевод часов, секундные интервалы. WebSocket радара на стенде недоступен. К7, поздние исходы и регрессия в итоговом виде выполнены один раз. Расход подписки из этого запуска не виден.

## Стенд и воспроизведение

Отдельное сетевое пространство только с `lo`. Страница открыта по `file://`, `fapi.binance.com` направлен на HTTPS `127.0.0.1`, CORS проверяет сам Chromium, `Origin: null`. Часы не подменялись, сроки настоящие. Вмешательства в страницу: флаг `__ENOT_TEST_FIXTURE__`, предусмотренный сборкой, и журнал, который оборачивает `fetch`, чтение и отмену тела без изменения результата. Нажатия — `element.click()`, кроме случая с мышью.

```sh
git fetch origin 53fa1b46a81a47b8f2829cfb150710dce9bfe1af
git worktree add --detach cand 53fa1b46a81a47b8f2829cfb150710dce9bfe1af
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
sha256sum fix/Enot-SYNTHETIC.html
# lo.py и lib.cjs без изменений из ответа №1177, коммит 70afe956a5c457d3c58c1aa4102a6257838fcf16
# sd.cjs из ответа №1194, коммит c9d70df762ea4059d316768a822a40cd931edd55; ob.cjs и patch.py из блоков ниже
python3 patch.py   # sd.cjs → sdF.cjs
H="$PWD/fix/Enot-SYNTHETIC.html"; r(){ QA_OUT=$1.json LANES=$2 unshare -rn python3 lo.py node $3 "$H" $4 > $1.log 2>&1 & }
r b1 12 ob.cjs B-429,B-418; r b2 12 ob.cjs B-503,B2-; wait                     # 24 случая, 2,5 мин
r f1 14 ob.cjs L-429,K7-; r f2 6 ob.cjs T-,H-,U-; r f3 6 ob.cjs L-2,L-5,L-403,K6-,C-,S-; r f4 2 ob.cjs R-race; wait   # 58 случаев, 2,5 мин
r m1 9 sdF.cjs RG-429,RG-418; r m2 9 sdF.cjs GR-429,GR-418; r m3 6 sdF.cjs RG-503,GR-503; r m4 2 sdF.cjs O-
r s1 6 sdF.cjs Q-,L-,N-; r s2 4 sdF.cjs PG-,PR-,C-race; wait                   # 68 случаев, 4,5 мин
```

### patch.py

```python
s=open('sd.cjs').read()
def c(a,b):
    global s
    assert s.count(a)==1; s=s.replace(a,b)
c("X.ok('klines графика прерваны до ответа: JS и сервер',gk.js==='AbortError'&&!!k.aborted&&!k.sent);","X.ok('F: klines графика не прерваны, статус ещё ждём',!gk.js&&!k.aborted&&!k.head);")
c("X.ok('после срока отменённого ответа свечи прежние',await V.C()===c.c15);","{const g=(await V.P()).findLast(x=>x.k==='fetch'&&x.who==='graph'&&x.p==='klines');X.ok('F: статус 200 устаревшего запроса увиден',g.js===200,g.js)}X.ok('после срока отменённого ответа свечи прежние',await V.C()===c.c15);")
c("gk.js==='AbortError'&&e.length===0&&SHARED","gk.js===200&&e.length===0&&SHARED")
c("/жду последний/.test(q.status)","/жду последний|Жду завершения/.test(q.status)")
open('sdF.cjs','w').write(s)
```

### ob.cjs

```js
'use strict';
// Кандидат F: статус уже отправленного графического GET. Настоящий Chromium, file://, HTTPS loopback, CORS. Часы не подменяются.
const L=require('./lib.cjs'),{browser,sleep,mono,HTML,fs,path,tmp}=L,https=require('node:https');
const wall=()=>performance.timeOrigin+performance.now(),r1=x=>x==null||!Number.isFinite(x)?null:+x.toFixed(1);
const EXP={'Access-Control-Expose-Headers':'Retry-After'};
// v: строка — виден JS; null — открытого заголовка нет в ответе; '!130' — заголовок отправлен, но CORS его не открывает.
const ref=(status,v)=>({status,h:v==null?EXP:v[0]==='!'?{'Retry-After':v.slice(1)}:{...EXP,'Retry-After':v}});
const STEP={'1m':6e4,'3m':18e4,'5m':3e5,'15m':9e5,'1h':36e5,'4h':144e5},BASE={BTCUSDT:100,ETHUSDT:200,SOLUSDT:300,XRPUSDT:400};
function klines(sym,f,add=0){const s=STEP[f],end=Math.floor(Date.now()/s)*s,b=(BASE[sym]||900)+add;return Array.from({length:61},(_,i)=>{const t=end-(60-i)*s,l=b+(i*13%19)*.25;return [t,String(l+1),String(l+3),String(l),String(l+2),'1',t+s-1]})}
// w — запрос получен, head — заголовки отправлены, sent — тело записано, aborted — соединение закрыто раньше.
async function server(){const S={log:[],plan:()=>null},srv=https.createServer({key:fs.readFileSync(path.join(tmp,'k.pem')),cert:fs.readFileSync(path.join(tmp,'c.pem'))},async(q,r)=>{
  const u=new URL(q.url,'https://x'),p=u.pathname.split('/').at(-1),g={w:wall(),p,sym:u.searchParams.get('symbol'),f:u.searchParams.get('interval'),m:q.method,origin:q.headers.origin};
  g.n=S.log.push(g);r.on('close',()=>{if(!r.writableFinished)g.aborted=wall()});if(p==='klines'&&g.w-S.cut<100)g.resend=true;const a=g.resend?{reset:true}:S.plan(g)||{};if(a.delay)await sleep(a.delay);if(g.aborted)return;
  if(a.reset){g.status='reset';S.cut=wall();return r.socket.destroy()}
  const h={'Content-Type':'application/json','Access-Control-Allow-Origin':'*',...a.h};if(a.nocors)delete h['Access-Control-Allow-Origin'];g.status=a.status||200;
  const b=JSON.stringify(g.status!==200?{code:-1}:p==='time'?{serverTime:Date.now()}:p==='klines'?klines(g.sym,g.f,a.add):{});
  g.head=wall();r.writeHead(g.status,h);if(a.split){r.write(b.slice(0,b.length>>1));await sleep(a.split);if(g.aborted)return;r.end(b.slice(b.length>>1))}else r.end(b);g.sent=wall()});
 await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));S.port=srv.address().port;S.close=()=>{srv.closeAllConnections();srv.close()};return S}
// Пассивный журнал страницы: отправка, заголовки, abort транспорта, конец тела, DOM.
const PROBE=`(()=>{const P=window.__P=[],t=()=>performance.timeOrigin+performance.now(),q=s=>document.querySelector(s),of=window.fetch;Error.stackTraceLimit=30;
window.fetch=function(u,o){const x=new URL(u),r={k:'fetch',t:t(),p:x.pathname.split('/').at(-1),sym:x.searchParams.get('symbol'),f:x.searchParams.get('interval'),who:/\\b(market|read)\\b/.test(Error().stack)?'graph':'radar'};P.push(r);
 o?.signal?.addEventListener('abort',()=>{r.abort=t()});const z=of.call(this,u,o);
 z.then(a=>{r.js=a.status;r.end=t();r.ra=a.headers.get('Retry-After');const j=a.json.bind(a),b=a.body;a.json=()=>{const w=j();w.then(()=>{r.body='json';r.done=t()},e=>{r.body=e.name;r.done=t()});return w};
  if(b){const c=b.cancel.bind(b);b.cancel=(...v)=>{r.body='cancel';r.done=t();return c(...v)}}},e=>{r.js=e.name;r.end=r.done=t()});return z};
const A={refresh:()=>q('#swRefresh').click(),auto:()=>q('#swAuto').click(),archive:()=>q('#swArchive').click(),run:()=>q('#run').click(),type:v=>{const e=q('#swSymbol');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},enter:()=>q('#swSymbol').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))};
window.__closed=()=>[...document.querySelectorAll('#swCanvas svg g title')].map(x=>x.textContent).filter(x=>x.includes(' O ')).slice(0,42).join('|');
window.__seq=async L=>{const z=performance.now()+15,R=[];for(const [ms,a] of L){const at=z+ms,d=at-performance.now()-5;if(d>0)await new Promise(r=>setTimeout(r,d));while(performance.now()<at);const r={k:'act',a,t:t()};P.push(r);const [n,v]=a.split('=');if(A[n])A[n](v);else q('#swPeriods [data-frame="'+a+'"]').click();R.push(r)}return R};
addEventListener('DOMContentLoaded',()=>{let last='';const s=x=>q(x).textContent,f=()=>{const v={price:s('#swPrice'),feed:s('#swFeed'),status:s('#swStatus'),head:s('#swHeading'),msg:s('#msg'),run:s('#run'),open:document.querySelectorAll('#swCanvas [data-open]').length,c:__closed()},j=JSON.stringify(v);if(j!==last){last=j;P.push({t:t(),k:'dom',...v})}};
new MutationObserver(f).observe(document.body,{subtree:true,childList:true,characterData:true});f()})})()`;
const cases={},out={},only=(process.argv[3]||'').split(',').filter(Boolean),add=(n,f)=>{cases[n]=f};
const LIVE=/каждые 10 с/,HOLD=/(Пауза до|Срок ограничения Binance неизвестен|Пауза по монотонным)/,STUCK=/Статус отменённого запроса неизвестен/,LOCAL=/(не менее|Временный отказ)/;
// Наибольшее число одновременных запросов графика: для страницы — до конца тела, отмены тела или ошибки; для сервера — до записи ответа или закрытия.
const over=I=>{let n=0,m=0;for(const [,d] of I.flatMap(([a,b])=>[[a,1],[b??Infinity,-1]]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]))m=Math.max(m,n+=d);return m};
async function run(name,fn){
 const S=await server(),R={checks:[],facts:{}},bs=[],X={S,R,ok:(n,v,d)=>R.checks.push([v?'PASS':'FAIL',n,d]),fact:(k,v)=>{R.facts[k]=v},
  async until(f,ms){const e=mono()+ms;while(mono()<e){if(await f())return true;await sleep(10)}return false},at:(t,s)=>sleep(Math.max(0,t+s*1000-wall())),
  async open(blocked){let p;if(blocked){p=fs.mkdtempSync(path.join(tmp,'b-'));fs.mkdirSync(path.join(p,'Default'));fs.writeFileSync(path.join(p,'Default','Preferences'),JSON.stringify({profile:{default_content_setting_values:{cookies:2}}}))}
   const B=await browser(S,p);bs.push(B);R.version=B.version;const V=await B.tab(null,true),{sessionId:s}=await B.send('Target.attachToTarget',{targetId:V.targetId,flatten:true});V.s=s;V.B=B;await B.send('Page.enable',{},s);await B.send('Page.addScriptToEvaluateOnNewDocument',{source:PROBE},s);
   V.P=()=>V.js('window.__P');V.seq=l=>V.js('__seq('+JSON.stringify(l)+')');V.C=()=>V.js('__closed()');V.live=async()=>{const u=await V.ui();return !!u.price&&u.open===1&&LIVE.test(u.feed)};V.now=()=>V.js('performance.timeOrigin+performance.now()');
   await V.go(HTML);if(!await X.until(V.live,8000))throw Error('нет свежего графика');
   for(const [f,re] of [['5m',/· 5/],['15m',/· 15/]]){await V.seq([[0,f]]);if(!await X.until(async()=>re.test((await V.ui()).head)&&await V.live(),4000))throw Error(f);V['c'+f]=await V.C()} // 5m и 15m в кэше, на экране 15m
   await sleep(1100);S.n0=S.log.length;return V},
  // Фоновая вкладка того же окна: настоящее document.hidden.
  async away(V){const {windowId}=await V.B.send('Browser.getWindowForTarget',{targetId:V.targetId});const {targetId}=await V.B.send('Target.createTarget',{url:'about:blank',windowId});await V.B.send('Target.activateTarget',{targetId:V.targetId});await X.until(async()=>!await V.js('document.hidden')&&await V.live(),8000);await sleep(1100);S.n0=S.log.length;
   return {hide:async()=>{await V.B.send('Target.activateTarget',{targetId});if(!await X.until(()=>V.js('document.hidden'),2000))throw Error('не скрыта')},back:async()=>{await V.B.send('Target.activateTarget',{targetId:V.targetId});await X.until(async()=>!await V.js('document.hidden'),2000)}}},
  // Протокол от первого действия.
  async rep(V,a){const P=await V.P(),z=a[0].t,F=P.filter(x=>x.k==='fetch'&&x.t>=z&&x.who==='graph'),G=S.log.filter(g=>g.w>=z&&g.p!=='exchangeInfo');
   return {P,z,F,G,no:F.find(x=>[403,418,429,500,503].includes(x.js)),max:over(F.map(x=>[x.t,x.done])),maxS:over(G.map(x=>[x.w,x.sent??x.aborted])),
    rows:F.map(x=>[x.p+(x.f?':'+x.sym.replace('USDT','')+':'+x.f:''),r1(x.t-z),x.js??'ждёт',r1(x.end-z),x.abort&&!(x.done<x.abort)?r1(x.abort-z):null,x.body??null,r1(x.done-z)])}},
  gets:async(V,t)=>(await V.P()).filter(x=>x.k==='fetch'&&x.t>t).map(x=>x.who+':'+x.p+'@'+r1(x.t-t)+'>'+x.js)};
 try{await fn(X)}catch(e){R.error=String(e.stack)}
 for(const b of bs)await b.kill().catch(()=>{});S.close();if(S.log.some(g=>g.m!=='GET'||g.origin!=='null'))R.error=(R.error||'')+' не GET или origin не null';out[name]=R;
 console.log('## '+name);for(const c of R.checks)console.log('  '+c[0]+' '+c[1]+(c[2]===undefined?'':' · '+JSON.stringify(c[2])));
 for(const k in R.facts)console.log('  FACT '+k+' · '+JSON.stringify(R.facts[k]));if(R.error)console.log('  ERROR '+R.error)}
const every=(ms,sec,f=()=>'refresh')=>Array.from({length:Math.round(sec*1000/ms)},(_,i)=>[i*ms,f(i)]);
const TRY=[[0,'refresh'],[120,'1h'],[240,'1m'],[360,'type=ETH'],[370,'enter'],[500,'type=BTC'],[520,'auto'],[640,'auto'],[760,'auto'],[880,'refresh']];
const KIND={known:s=>String(s),abc:()=>'abc',unexposed:s=>'!'+s};
// Общие проверки после первого видимого отказа. sec: число — срок, 0 — срок неизвестен, -20 — только местная пауза 20 с.
async function after(X,V,a,sec,o={}){const r=await X.rep(V,a),z=r.no?.end;if(!z)return X.ok('JS увидел отказ',false,r.rows);
 X.fact('GET страница / сервер',[r.F.length,r.G.length]);X.fact('первый видимый отказ, мс от первого нажатия',r1(z-r.z));X.fact('одновременно: страница / сервер',[r.max,r.maxS]);if(o.rows!==false)X.fact('[запрос, отправка, JS, заголовки, abort, тело, конец]',r.rows);
 X.ok('одновременно ≤2 запросов графика',r.max<=2,r.max);X.ok('после первого видимого отказа 0 новых GET, пока идут нажатия',!r.F.some(x=>x.t>z)&&!r.G.some(x=>x.w>z+5),r.F.filter(x=>x.t>z).length);
 X.ok('ни один отправленный запрос не прерван до заголовков',r.F.every(x=>Number.isInteger(x.js))&&!r.G.some(x=>x.aborted&&!x.head));
 const d=r.P.find(x=>x.k==='dom'&&x.t>=z-1&&!x.price&&!x.open);X.fact('отказ → DOM без цены, мс',r1(Math.max(0,d?.t-z)));
 const u=await V.ui();X.ok('цены и открытой свечи нет, причина названа',!u.price&&!u.open&&(sec<0?LOCAL:HOLD).test(u.status),{feed:u.feed,status:u.status});
 const last=Math.max(...r.F.map(x=>x.end)),base=sec<0?last:z,S=sec<0?-sec:sec;
 for(const s of S?[Math.max(3,S*.1),S/2,S-3]:[20,65,121]){await X.at(base,s);await V.seq(TRY)}
 const e=await X.gets(V,z);X.ok(S?'три серии до срока: 0 GET':'три серии за 122 с: 0 GET',e.length===0&&!X.S.log.some(g=>g.w>last+5),e);
 if(S){X.S.plan=()=>null;const n=X.S.log.length;await X.at(base,S+1.5);const w=await V.ui();if(w.auto==='Включить рынок')await V.seq([[0,'auto']]);X.ok('после срока явный старт даёт свежую цену',await X.until(V.live,3000),(await V.ui()).feed);X.ok('первый GET не раньше срока',X.S.log[n]&&X.S.log[n].w-base>=S*1000-5,r1((X.S.log[n]?.w-base)/1000))}}

// К5. Отказ на каждый запрос, нажатия чаще ответа.
for(const st of [429,418,503])for(const k of ['known','abc','unexposed'])for(const [ms,rtt] of [[100,150],[300,400]])add('B-'+st+'-'+k+'-'+ms,async X=>{const V=await X.open(),s=st===503?30:130;X.S.plan=()=>({...ref(st,KIND[k](s)),delay:rtt});const a=await V.seq(every(ms,6));await sleep(rtt+100);
 X.ok('закрытые свечи прежние',await V.C()===V.c15m);await after(X,V,a,k==='known'?s:st===503&&k==='unexposed'?-20:0)});
add('B2-oneshot',async X=>{const V=await X.open();await V.seq([[0,'auto']]);await sleep(1100);X.S.plan=()=>({...ref(429,'130'),delay:150});const a=await V.seq(every(100,6));await sleep(250);await after(X,V,a,130)});
add('B2-mixed',async X=>{const V=await X.open(),m=['refresh','1h','type=ETH','enter','1m','type=SOL','enter','4h'];X.S.plan=()=>({...ref(429,'130'),delay:400});const a=await V.seq(every(100,6,i=>m[i%8]));await sleep(500);await after(X,V,a,130)});
add('B2-klines',async X=>{const V=await X.open();X.S.plan=g=>g.p==='klines'?{...ref(429,'130'),delay:150}:null;const a=await V.seq(every(100,6));await sleep(250);await after(X,V,a,130)});
for(const [ms,rtt] of [[100,150],[300,400]])add('B2-mid-'+ms,async X=>{const V=await X.open();X.S.plan=g=>wall()<X.t0?{delay:rtt}:{...ref(429,'130'),delay:rtt};X.t0=wall()+3000;const a=await V.seq(every(ms,6));await sleep(rtt+100);const g=X.S.log.find(x=>x.w>=a[0].t&&x.status===429),r=await X.rep(V,a);X.fact('GET до первого запроса с отказом и после него',[r.G.filter(x=>x.w<g.w).length,r.G.filter(x=>x.w>g.w).length]);await after(X,V,a,130)});
add('B2-mouse',async X=>{const V=await X.open(),{x,y}=await V.js("(()=>{const e=document.querySelector('#swRefresh');e.scrollIntoView({block:'center'});e.addEventListener('click',v=>__P.push({k:'act',t:performance.timeOrigin+performance.now(),trusted:v.isTrusted}),true);const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()");
 const n=(await V.P()).length;X.S.plan=()=>({...ref(429,'130'),delay:400});for(let i=0;i<40;i++){for(const type of ['mousePressed','mouseReleased'])await V.B.send('Input.dispatchMouseEvent',{type,x,y,button:'left',clickCount:1},V.s);await sleep(80)}await sleep(500);const a=(await V.P()).slice(n).filter(x=>x.k==='act');X.ok('40 настоящих щелчков',a.length===40&&a.every(x=>x.trusted));await after(X,V,a,130)});

// Места заняты медленными 200: последний выбор ждёт, старые свечи (+50) не попадают в график и кэш.
for(const ep of ['time','klines'])add('C-slots-'+ep,async X=>{const V=await X.open(),m=['1h','1m','3m','4h'];X.S.plan=g=>g.p===ep&&wall()<X.t0?{delay:3000,add:50}:null;X.t0=wall()+2900;const a=await V.seq(every(100,2.8,i=>m[i%4])),u=await V.ui();X.ok('ожидание названо, цены нет',/Жду завершения|жду последний/.test(u.status)&&!u.price&&!u.open,u.status);
 await X.until(V.live,8000);const r=await X.rep(V,a),k=r.F.filter(x=>x.p==='klines'&&x.body==='json');X.fact('запросы',r.rows);X.ok('одновременно ≤2 запросов графика',r.max<=2,[r.max,r.maxS]);X.ok('показан последний выбор 4h, другие свечи не прочитаны',k.length===1&&k[0].f==='4h'&&/· 4/.test((await V.ui()).head)&&await V.live(),k.map(x=>x.f));
 X.ok('в графике нет устаревших свечей',!/O 1[5-9]\d/.test(await V.C()));await V.seq([[0,'auto']]);await sleep(1100);const g=[];for(const f of ['1h','1m','3m']){const n=X.S.log.length;await V.seq([[0,f]]);await sleep(300);g.push(X.S.log.length-n)}X.ok('устаревшие интервалы в кэш не записаны (каждый требует 2 GET)',g.every(x=>x===2),g)});

// Поздний исход устаревшего запроса при разных состояниях страницы. Держим klines первого «Обновить».
const LATE={timeout:{delay:2e4},reset:{delay:1200,reset:true},nocors:{...ref(429,'130'),nocors:true,delay:1200},'429':{...ref(429,'130'),delay:1200},'503hidden':{...ref(503,'!30'),delay:1200},'503v5':{...ref(503,'5'),delay:1200},'503v0':{...ref(503,'0'),delay:1200},'500':{status:500,delay:1200},'403':{status:403,delay:1200},'200':{delay:1200,add:50},'200split':{split:1200,add:50}};
const STICKY=['timeout','reset','nocors','403'];
async function late(X,k,state,blocked){const V=await X.open(blocked),t=state==='hidden'?await X.away(V):null;let first=true;X.S.plan=g=>g.p==='klines'&&first?(first=false,LATE[k]):null;
 const a=await V.seq([[0,'refresh'],...(state==='live'?[[300,'refresh']]:state==='paused'?[[300,'auto']]:state==='archive'?[[300,'archive']]:[])]);if(t){await sleep(150);await t.hide()}await sleep(400);const b=await V.ui(),c=await V.C();if(state==='live')X.ok('новый поток живой до позднего исхода',await V.live());
 await X.at(a[0].t,k==='timeout'?(t?8.6:7.4):1.6);const r=await X.rep(V,a),o=r.F.find(x=>x.p==='klines'),u=await V.ui();X.fact('устаревший запрос',{JS:o.js,заголовкиИлиОшибка:r1(o.end-o.t),abort:o.abort?r1(o.abort-o.t):null,тело:o.body??null,повторовБраузера:X.S.log.filter(g=>g.resend).length});return {V,t,a,b,c,r,o,u}}
const ALL=[[0,'refresh'],[120,'1h'],[240,'type=ETH'],[250,'enter'],[380,'type=BTC'],[400,'auto'],[520,'refresh'],[700,'1m']];
for(const k of ['timeout','reset','nocors'])for(const st of ['live','paused','archive','hidden'])add('T-'+k+'-'+st,async X=>{const {V,t,b,c,o,u}=await late(X,k,st);X.ok('исход скрыт от JS',o.js===(k==='timeout'?'AbortError':'TypeError')&&(k!=='timeout'||Math.abs(o.end-o.t-7000)<(st==='hidden'?1100:60)),r1(o.end-o.t));
 if(st==='live')X.ok('поток остановлен, причина названа, закрытые свечи прежние',!u.price&&!u.open&&STUCK.test(u.status)&&await V.C()===c,{feed:u.feed,status:u.status});else if(st!=='hidden')X.ok('экран не изменён',u.feed===b.feed&&u.head===b.head&&await V.C()===c,u.feed);
 const n=X.S.log.length;if(t){await t.back();await sleep(400);X.fact('после возврата',{feed:(await V.ui()).feed,status:(await V.ui()).status})}await V.seq(ALL);await sleep(300);const w=await V.ui();X.ok('ручные действия: 0 GET, причина названа',X.S.log.length===n&&/неизвестен или доступ отклонён/.test(w.status)&&!w.price,w.status);
 await V.seq([[0,'type=BTC'],[10,'5m']]);await sleep(60);const y=await V.ui();X.ok('кэш 5m открывается честно, 0 GET',await V.C()===V.c5m&&/Сохранённый снимок/.test(y.feed)&&!y.price&&X.S.log.length===n,y.feed);await V.seq([[0,'archive']]);await sleep(60);X.ok('архив открывается, 0 GET',/Архив BTC/.test((await V.ui()).feed)&&X.S.log.length===n);
 await sleep(11000);await V.seq(ALL);await sleep(300);X.ok('через 12 с то же: 0 GET',X.S.log.length===n);if(st==='live'){await V.go(HTML);await sleep(700);X.fact('GET после перезагрузки (граница документа)',X.S.log.length-n)}});
for(const st of ['live','paused','archive','hidden'])add('L-429-'+st,async X=>{const {V,t,b,c,o,u}=await late(X,'429',st),z=o.end;X.ok('JS увидел 429 и срок',o.js===429&&o.ra==='130');if(st==='live')X.ok('поток остановлен, срок назван',!u.price&&!u.open&&HOLD.test(u.status)&&await V.C()===c,u.status);else if(st!=='hidden')X.ok('экран графика не изменён',u.feed===b.feed&&await V.C()===c,u.feed);
 X.ok('пауза записана',Object.keys(await V.store()).length===1);if(t)await t.back();for(const s of [3,64,126]){await X.at(z,s);await V.seq(ALL)}await sleep(200);const e=await X.gets(V,z);X.ok('0 GET до 127 с',e.length===0,e);X.S.plan=()=>null;await X.at(z,131.5);await V.seq([[0,'type=BTC'],[20,'auto']]);X.ok('явный старт после срока живой',await X.until(V.live,3000))});
for(const k of ['200','200split'])for(const st of ['live','paused','archive','hidden'])add('L-'+k+'-'+st,async X=>{const {V,t,b,c,o,u}=await late(X,k,st);X.ok('статус 200 увиден, тело не прочитано',o.js===200&&o.body!=='json',o.body);X.ok('экран и закрытые свечи не изменены',await V.C()===c&&(st==='live'?await V.live():u.feed===b.feed),u.feed);const n=X.S.log.length;
 if(t){await t.back();await sleep(500);X.ok('возврат: один цикл, цена живая',X.S.log.length===n+2&&await V.live(),X.S.log.length-n)}else if(st!=='live'){await sleep(11000);X.ok('сам не возобновился: 0 GET за 11 с',X.S.log.length===n)}else{await sleep(10000);X.ok('цикл прежний: 2 GET за 10 с',X.S.log.length===n+2&&await V.live(),X.S.log.length-n)}});
for(const [k,s] of [['503hidden',20],['503v5',5],['503v0',20],['500',20],['403',0]])add('L-'+k+'-live',async X=>{const {V,c,o,u}=await late(X,k,'live'),z=o.end;X.ok('поток остановлен, причина названа',!u.price&&!u.open&&await V.C()===c&&(s===5?HOLD:s?LOCAL:STUCK).test(u.status),{feed:u.feed,status:u.status});
 for(const w of s===5?[2,3.8]:s?[2,10,18.5]:[2,12,24]){await X.at(z,w);await V.seq(ALL.filter(x=>x[1]!=='auto'))}await sleep(150);const e=await X.gets(V,z);X.ok(s?'0 GET до срока '+s+' с':'0 GET за 25 с',e.length===0,e);if(s){await X.at(z,s+.3);X.ok('сам не возобновился',(await X.gets(V,z)).length===0);await V.seq([[0,'type=BTC'],[20,'auto']]);X.ok('явный старт после срока живой',await X.until(V.live,3000))}});
add('L-429-radar',async X=>{const V=await X.open();let first=true;X.S.plan=g=>g.p==='exchangeInfo'?{delay:3000}:g.p==='klines'&&first?(first=false,LATE['429']):null;await V.seq([[0,'refresh'],[300,'refresh'],[600,'run']]);await sleep(1200);const P=await V.P(),z=P.find(x=>x.js===429).end,e=P.findLast(x=>x.p==='exchangeInfo'),u=await V.ui();X.ok('поздний 429 графика останавливает и радар: exchangeInfo прерван, срок назван',e.js==='AbortError'&&e.end>=z&&HOLD.test(u.radar)&&HOLD.test(u.status),u.radar);await V.seq(TRY.concat([[1000,'run']]));await sleep(200);X.ok('0 GET',(await X.gets(V,z)).length===0)});
// Текущий (не устаревший) запрос: прежние правила.
for(const k of ['timeout','reset','nocors'])add('U-current-'+k,async X=>{const V=await X.open();X.S.plan=g=>g.p==='klines'?LATE[k]:null;const a=await V.seq([[0,'refresh']]);await X.at(a[0].t,k==='timeout'?7.4:1.6);const u=await V.ui(),n=X.S.log.length;X.S.plan=()=>null;X.fact('экран',{feed:u.feed,status:u.status,auto:u.auto});await V.seq([[0,'refresh']]);await sleep(500);X.fact('ручной повтор: GET',X.S.log.length-n);X.ok('цена вернулась или снимок разовый',await V.live()||/Разовый снимок/.test((await V.ui()).feed),(await V.ui()).feed)});

// Пауза и скрытие при двух занятых местах и ожидающем последнем выборе.
for(const how of ['pause','hide'])for(const k of ['200','429'])add('H-'+how+'-'+k,async X=>{const V=await X.open(),t=how==='hide'?await X.away(V):null;X.S.plan=()=>wall()<X.t0?{...(k==='429'?ref(429,'130'):{add:50}),delay:1800}:null;X.t0=wall()+1500;const a=await V.seq([[0,'refresh'],[100,'1h'],[200,'5m'],[350,'refresh'],...(t?[]:[[500,'auto']])]);if(t)await t.hide();const h=await V.now();await sleep(3500);const r=await X.rep(V,a),u=await V.ui();X.fact('запросы',r.rows);X.fact(how+', мс от первого нажатия',r1(h-r.z));
 X.ok('2 GET всего, после '+(t?'скрытия':'паузы')+' 0',r.F.length===2&&r.G.length===2&&r.max===2,r.F.length);X.ok('оба статуса увидены',r.F.every(x=>x.js===+k));X.ok('цены нет, закрытые свечи прежние',!u.price&&!u.open&&await V.C()===V.c15m,u.feed);const n=X.S.log.length;
 if(t)await t.back();else await V.seq([[0,'auto']]);await sleep(600);const w=await V.ui();X.fact('после возврата или старта',{feed:w.feed,status:w.status,head:w.head});if(k==='429')X.ok('до срока 0 GET, срок назван',X.S.log.length===n&&HOLD.test(w.status+w.radar)&&!w.price,w.status);else X.ok('один цикл, цена живая',X.S.log.length===n+2&&await V.live(),X.S.log.length-n)});

// К6. Подпись кэша.
const LABEL=/^Сохранённый снимок Binance · автообновление выключено$/;
add('K6-quiet',async X=>{const V=await X.open();await V.seq([[0,'auto']]);await sleep(1200);X.S.plan=()=>({delay:900,add:50});const a=await V.seq([[0,'refresh'],[100,'refresh'],[200,'refresh'],[500,'5m']]);const n=X.S.log.length;await sleep(4000);const u=await V.ui();X.fact('экран',{feed:u.feed,status:u.status,head:u.head});X.ok('5m из кэша, 0 GET за 4 с, цены нет',X.S.log.length===n&&/· 5/.test(u.head)&&await V.C()===V.c5m&&!u.price&&!u.open);X.ok('подпись: сохранённый снимок, обновление выключено, без «короткой паузы»',LABEL.test(u.feed)&&!u.status,u.feed);
 X.S.plan=()=>null;await V.seq([[0,'refresh']]);await sleep(400);const w=await V.ui();X.ok('свежий разовый снимок подписан иначе',/^Разовый снимок/.test(w.feed)&&X.S.log.length===n+2,w.feed)});
add('K6-plain',async X=>{const V=await X.open();await V.seq([[0,'auto']]);const n=X.S.log.length;for(const f of ['5m','15m','5m']){await V.seq([[0,f]]);await sleep(40);const u=await V.ui();X.ok(f+': подпись честная, 0 GET, цены нет',LABEL.test(u.feed)&&X.S.log.length===n&&!u.price&&!u.open&&await V.C()===V['c'+f],u.feed)}});
add('K6-pause',async X=>{const V=await X.open();X.S.plan=()=>({...ref(429,'130'),delay:100});await V.seq([[0,'refresh']]);await sleep(300);const n=X.S.log.length;await V.seq([[0,'5m']]);await sleep(60);const u=await V.ui();X.ok('во время паузы: подпись честная, 0 GET',LABEL.test(u.feed)&&X.S.log.length===n&&await V.C()===V.c5m,{feed:u.feed,status:u.status})});

// К7 вперёд: короткая пауза радара, длинный отказ графику.
for(const bl of [0,1])for(const [k,rs,rv,gs,gv,gd] of [['503-5+429-130',503,'5',429,'130',600],['503-5+503-30',503,'5',503,'30',600],['expired',503,'1',429,'130',3000],['expired-start',503,'1',429,'130',3000]])add('K7-'+k+(bl?'-blocked':''),async X=>{const V=await X.open(bl);let armed=true;X.S.plan=g=>!armed?null:g.p==='exchangeInfo'?{...ref(rs,rv),delay:150}:g.p==='klines'?{...ref(gs,gv),delay:gd}:null;
 const a=await V.seq([[0,'refresh'],[60,'run']]);await X.until(async()=>(await V.P()).some(x=>x.who==='radar'&&x.js===rs),3000);await sleep(60);const P=await V.P(),h=P.find(x=>x.who==='radar'&&x.js===rs).end,u=await V.ui(),d=P.find(x=>x.k==='dom'&&x.t>=h-1&&/общая пауза/.test(x.feed));X.ok('график остановлен сразу, его запрос ещё в пути',!!d&&!u.price&&!u.open&&!P.findLast(x=>x.p==='klines').js,r1(d?.t-h));X.fact('статус графика при короткой паузе',u.status);
 if(k==='expired-start'){await X.at(h,1.5);await V.seq([[0,'auto'],[200,'run']])}
 await X.until(async()=>(await V.P()).some(x=>x.who==='graph'&&x.js===gs),6000);await sleep(80);const Q=await V.P(),l=Q.find(x=>x.who==='graph'&&x.js===gs),z=l.end,w=await V.ui(),between=Q.filter(x=>x.k==='fetch'&&x.t>h&&x.t<z);X.fact('короткая пауза → длинный отказ, мс',r1(z-h));X.fact('GET между ними',between.map(x=>x.who+':'+x.p+'@'+r1(x.t-h)));X.ok('длинный отказ увиден JS',l.ra===gv);if(k!=='expired-start')X.ok('между отказами 0 GET',between.length===0);
 X.fact('экран после длинного отказа',{feed:w.feed,status:w.status,radar:w.radar});X.ok('статус графика называет новый срок, а не истёкший',w.status===w.radar,{график:w.status,радар:w.radar});if(!bl)X.fact('записей паузы',Object.keys(await V.store()).length);
 const s=+gv;for(const q of [Math.max(0,h/1000+5.5-z/1000),s/2,s-3]){await X.at(z,q);await V.seq([...TRY,[1000,'run'],[1150,'refresh']])}await sleep(300);const e=await X.gets(V,z);X.ok('до длинного срока 0 GET графика и радара',e.length===0&&!X.S.log.some(g=>g.w>z+5),e);
 armed=false;const y1=Math.max(...(await V.P()).filter(x=>x.js===gs&&x.who==='graph').map(x=>x.end));await X.at(y1,s+1.5);X.ok('сам не возобновился',(await X.gets(V,z)).length===0);const y=await V.ui();await V.seq(y.auto==='Включить рынок'?[[0,'type=BTC'],[20,'auto']]:[[0,'refresh']]);X.ok('явный старт после срока живой',await X.until(V.live,3000),(await V.ui()).feed)});
add('K7-reset',async X=>{const V=await X.open();X.S.plan=g=>g.p==='exchangeInfo'?{...ref(503,'5'),delay:150}:g.p==='klines'?{delay:600,reset:true}:null;const a=await V.seq([[0,'refresh'],[60,'run']]);await sleep(900);X.S.plan=()=>null;const n=X.S.log.length;await X.at(a[0].t,6.5);await V.seq([[0,'auto'],[200,'refresh']]);await sleep(300);X.ok('после короткой паузы статус графика неизвестен: 0 GET',X.S.log.length===n,(await V.ui()).status)});

// Гонка: поздний отказ устаревшего klines рядом со свежими данными нового цикла.
for(const [k,p] of [['429',ref(429,'130')],['503',ref(503,'!30')]])add('R-race-'+k,async X=>{const V=await X.open(),T={ценаДоОтказа:0,безЦены:0},rows=[];let bad=0;for(let i=0;i<40;i++){await V.js('localStorage.clear()');X.S.plan=()=>null;await V.go(HTML);if(!await X.until(V.live,4000))throw Error('старт '+i);const d=(i%20)-10;let n=0;X.S.plan=g=>g.p!=='klines'?null:++n===1?{...p,delay:200}:{delay:Math.max(0,95+d)};
  const a=await V.seq([[0,'refresh'],[100,'refresh']]);await sleep(330);const r=await X.rep(V,a),z=r.no?.end,D=r.P.filter(x=>x.k==='dom'),m=D.find(x=>x.t>a[1].t&&x.price),u=await V.ui(),v=!z||D.some(x=>x.t>z+2&&x.price)||!!u.price||!!u.open||r.F.some(x=>x.t>z)||LIVE.test(u.feed)||r.max>2;if(v)bad++;m?T.ценаДоОтказа++:T.безЦены++;rows.push([d,r1(r.F.at(-1).end-z),m?r1(m.t-z):null,v?'!':''])}
 X.fact('исходы',T);X.fact('[сдвиг, новые klines−отказ, цена−отказ]',rows);X.ok('после позднего отказа цены нет, 0 GET (40 шагов)',bad===0,bad)});

// Границы скорости.
const top=G=>Math.max(0,...G.map(x=>G.filter(y=>y.w>=x.w&&y.w<x.w+1000).length));
add('S-fast',async X=>{const V=await X.open(),a=await V.seq(every(50,6));await sleep(200);const r=await X.rep(V,a);X.fact('120 нажатий за 6 с, быстрые ответы',{GET:r.G.length,максЗа1с:top(r.G),одновременно:r.max});X.ok('≤2 одновременно, график живой',r.max<=2&&await V.live())});
add('S-held',async X=>{const V=await X.open();let n=0;X.S.plan=g=>g.p==='klines'&&++n===1?{...ref(429,'130'),delay:5000}:null;const a=await V.seq(every(50,6));await sleep(300);const r=await X.rep(V,a),z=r.no.end;X.fact('первый запрос держит 429 пять секунд, остальные быстрые',{GETдоОтказа:r.F.filter(x=>x.t<z).length,GETпосле:r.F.filter(x=>x.t>z).length,отказНаМс:r1(z-r.z),максЗа1с:top(r.G),одновременно:r.max});X.ok('после отказа 0 GET, ≤2 одновременно, цены нет',!r.F.some(x=>x.t>z)&&r.max<=2&&!(await V.ui()).price)});
for(const [k,p] of [['time','time'],['klines','klines']])add('S-slow-'+k,async X=>{const V=await X.open();X.S.plan=g=>g.p===p?{delay:2500}:null;const a=await V.seq(every(50,6));await sleep(100);const r=await X.rep(V,a);X.fact('120 нажатий за 6 с, '+p+' 2,5 с',{GET:r.G.length,максЗа1с:top(r.G),одновременно:[r.max,r.maxS]});X.ok('≤2 одновременно',r.max<=2);X.S.plan=()=>null;X.ok('после остановки нажатий график живой',await X.until(V.live,6000))});
add('S-reload',async X=>{const V=await X.open();X.S.plan=()=>({...ref(429,'130'),delay:500});const n=X.S.log.length;for(let i=0;i<8;i++){await V.B.send('Page.reload',{},V.s);await X.until(()=>V.js("document.readyState==='complete'&&window.__P?.some(x=>x.k==='fetch')").catch(()=>0),3000);await sleep(60)}X.fact('8 перезагрузок, 429 через 500 мс',{GET:X.S.log.length-n,записейПаузы:Object.keys(await V.store()).length});await sleep(700);X.fact('без перезагрузки статус увиден, записей',Object.keys(await V.store()).length)});
(async()=>{const t=Date.now(),q=Object.entries(cases).filter(([k])=>!only.length||only.some(o=>k.startsWith(o)));
 await Promise.all(Array.from({length:+process.env.LANES||3},async(_,i)=>{await sleep(i*900);while(q.length)await run(...q.shift())}));
 fs.writeFileSync(process.env.QA_OUT||'result.json',JSON.stringify(out,null,1));const c=Object.values(out).flatMap(r=>r.checks),k=s=>c.filter(x=>x[0]===s).length;
 console.log('ИТОГ случаев '+Object.keys(out).length+' PASS '+k('PASS')+' FAIL '+k('FAIL')+' ERROR '+Object.values(out).filter(r=>r.error).length+' · '+((Date.now()-t)/1000|0)+' с · '+Object.values(out)[0]?.version);process.exit()})();
```
