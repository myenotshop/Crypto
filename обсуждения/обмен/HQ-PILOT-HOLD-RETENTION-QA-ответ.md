# HQ-PILOT-HOLD-RETENTION-QA · ответ

ID: HQ-PILOT-HOLD-RETENTION-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1201](https://github.com/myenotshop/Crypto/pull/1201)

Для Стаса — если биржа просит остановиться, программа теперь дожидается ответа на все уже отправленные запросы и не пропускает более долгий запрет. Если запрет не удалось сохранить, рынок остаётся выключенным, архив работает. Есть и новая помеха: после обычной остановки радара график иногда выключается сам, и его надо включать вручную. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `810f14f1f7f175bcb174d5b8c0cfb887eca1dc1e` |
| Кандидат G | `53e64508fcaa007f3c000972ba215380b7115849`, 109/109 файлов `screener/radar` совпали с Git blobs |
| HTML G | сборка `chart-fixture1160.cjs`, SHA256 `75e4db8a994c783a818c4583508505c3ae42ce7ae845ddc7929758f2e8ec6879`, совпал с заданным |
| Контроль F | `53fa1b46a81a47b8f2829cfb150710dce9bfe1af`, HTML `1e887d1897b6dad0e826ef0b6239076db16ffbc48386bb17bfa3b90d2664db09` |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux, `file://` |

## Вывод

На G 66 случаев: **372 PASS, 6 FAIL**. Обратный К7, новая часть прямого К7 и К8 выполнены, кроме одного вида ответа (строка 3). Решение о приёмке за Людочкой.

| № | Расхождение | FAIL | На F | Вес |
|---|---|---|---|---|
| 1 | Обычная остановка радара или быстрый возврат на вкладку выключает автообновление графика | 2 | нет, **новое в G** | средний |
| 2 | По HTTP/1.1 сервер получает ещё 8 GET радара после первого 429 | 2 | 0 GET, **новое в G** | зависит от протокола Binance, он не проверен |
| 3 | Поздний 5xx радара без видимого срока не даёт никакой паузы | 2 | так же | средний, прежнее |

**1. График выключается без отказа сервера.** Радар ждёт заголовки, его останавливают кнопкой. Если в это время график обновляется, он получает «Пауза · жду статусы уже отправленных запросов» и останавливается совсем. Радару приходят обычные 200, но через 10 с график всё ещё выключен, нужна кнопка «Включить рынок». То же при уходе с вкладки и возврате через 0,2 с. На F график в обоих случаях продолжал обновляться. Если обновление графика не попало в ожидание, G тоже продолжает сам.
Предлагаю отделить ожидание статуса от запрета: при ожидании откладывать обновление графика, а не выключать его.

**2. Очередь внутри браузера.** По HTTP/1.1 Chrome держит 6 соединений. Из 14 вызовов `fetch` сервер видит 6, ещё 8 ждут в браузере. G их не прерывает, поэтому после первого 429 они всё равно уходят на сервер. JS новых запросов не создаёт. По HTTP/2 все 14 уходят сразу, эффекта нет.

**3. 5xx без срока.** 14 поздних 503 с закрытым через CORS `Retry-After` или 14 ответов 500: следующее нажатие «Обновить» сразу даёт GET. Для собственного запроса графика такая же ошибка даёт паузу 20 с. Неостановленный радар ведёт себя так же и на F, и на G, то есть это прежнее правило.

## Обратный К7

Настоящий проход радара, 14 запросов свечей ждут заголовки. График получает `503`, `Retry-After: 2`. Заголовки радара приходят через 2,6 с после конца этого срока. Между ними две серии по 12 действий: «Обновить», интервалы, ETH, «Пауза», «Включить рынок», запуск радара.

| Поздний ответ радара | Между отказами | После | Итог |
|---|---|---|---|
| 429 и 418 `130`, 503 `30` | 0 GET | 0 GET до срока, сам не возобновился, явный старт живой | PASS |
| 429 `abc`, 503 `abc`, 418 с закрытым заголовком | 0 GET | 0 GET за 122 с | PASS |
| 403, 429 без CORS, обрыв, тайм-аут 7 с | 0 GET | 0 GET за 26 с, кэш и архив открываются | PASS |
| 200 | 0 GET | запрет снят, явный старт сразу живой | PASS |
| 503 с закрытым заголовком, 500 | 0 GET | GET сразу | **FAIL**, строка 3 |

- Все 14 статусов дождались в каждом случае. До заголовков прерваны только запросы с тайм-аутом. Тело не прочитано, экран радара прежний.
- GET радара: 14 в JS и 14 на сервере.
- Отказ → цена исчезла из DOM: медиана 6,2 мс, максимум 18,7 мс, 15 замеров.
- Короткий отказ внутри самого пакета радара (один 503 `2`, остальные 13 позже): 429, 503 `abc`, тайм-аут и 200 — PASS.
- Гонка: заголовки 429 от −117 до +112 мс относительно конца короткого срока, «Обновить» каждые 20 мс, 20 сдвигов — 0 GET.

### Протокол, 429 `130`

Мс от короткого отказа графика, первый и последний из 14 запросов.

| Кандидат | Отправка | Заголовки | Прерывание | Тело | Следующий GET |
|---|---|---|---|---|---|
| G | −909,7 … −623,1 | 429 на 4598,4 … 4599,9 | нет | отменено | после срока 130 с |
| F | до отказа | не получены, `AbortError` | при остановке | — | **на 2178,5** |

## Прямой К7, новая часть G

График ждёт заголовки `klines`, радар получает 503 `2`. Через 2,15 с, уже после срока, нажаты «Включить рынок» и запуск радара, затем две серии действий.

| Ответ графика через 3,4 с после срока, тайм-аут 4,4 с | G | F |
|---|---|---|
| 429, 418, 503 `30`, 429 `abc`, 403, 429 без CORS, обрыв, тайм-аут, 200, 500, 503 с закрытым заголовком | 0 GET до статуса, 11 случаев PASS | 2 GET на 2166 мс во всех четырёх проверенных: 429, 429 `abc`, тайм-аут, 200 |
| 429, в пути два запроса графика | 0 GET, PASS | тоже 0 GET: оба места заняты |

После статуса действует его собственное правило: срок, неизвестный срок, пауза 20 с или явный старт.

## Скрытие, остановка, пределы

- Скрытие вкладки и ручная остановка радара, поздние 429 и тайм-аут: 14 статусов дождались, новых запросов радара 0, запрет действует — PASS.
- **Цена решения:** если после обычной остановки радара хотя бы один запрос не ответил за 7 с, и график, и радар закрыты до перезагрузки страницы. Так требует ASK.
- Полный проход 40 монет с задержкой 350 мс и частыми «Обновить»: одновременно радар 14, график 2, всего на сервере 16. GET радара 44 в JS и 44 на сервере, всех 50 и 50. По HTTP/1.1 на сервере одновременно 6.
- Два прохода радара одновременно из интерфейса не получить: между стартами 55 с, а заголовки ждут не дольше 7 с. Предел 14 между проходами не проверен.

## К8 · хранилище

**Отказ после отправки.** Настоящее переполнение (`QuotaExceededError`) и подмена методов: запись, чтение, обратная сверка, удаление. Источник — график или 14 поздних 429 радара. Ответы: 429 `130`, 429 `abc`, 503 `2`.

- Предупреждение появляется всегда. Если не удалась запись, оно называет срок или его неизвестность. Последующая ошибка чтения его не затирает.
- Хранилище восстановлено в том же документе, срок прошёл: 0 GET до 139 с при 429 и до 25 с при 503 `2`. Предупреждение остаётся, «Радар можно запустить» не появляется.
- Кэш 5m и архив открываются без запросов, подписи честные.
- **Мелочь, не FAIL.** После 503 `2` график до 20 с пишет «повтор через 20 с», хотя повтора не будет. На 20-й секунде 0 GET, и он останавливается.

**Холодный старт.** Шесть вариантов: запрет данных сайта в Chrome (`SecurityError`), настоящее переполнение (чтение работает, запись нет), отказ чтения, записи, сверки, удаления.

- 0 GET при старте и при всех нажатиях сразу и через 12 с. Причина названа, архив открывается.
- В пяти вариантах хранилище восстановлено: в том же документе 0 GET, после перезагрузки 2 GET и живая цена. При запрете в Chrome восстановление не проверяла.
- F при отказе записи запустился без предупреждения: 2 GET сразу, 80 всего после двух серий нажатий.

**Отказ и очистка — разные случаи.**

| Случай | В том же документе | После перезагрузки |
|---|---|---|
| Запрет записан | 0 GET | 0 GET |
| Запись удалась, затем `localStorage.clear()` | 0 GET до 61 с, ложного предупреждения нет | **2 GET** |
| Запрет не записан, хранилище освобождено | 0 GET | **2 GET** |

Утраченный запрет перезагрузку не переживает.

## Адресная регрессия, PASS

Старт 2 GET и живая цена без предупреждений, пробная запись удалена. 8 GET за 31 с. Собственный 500: цена убрана, 0 GET до 20 с, затем график вернулся сам. Кэш, архив и повторное включение рынка в порядке.

## Как проверяла

- [Критерии](#критерии-до-запуска) записаны до первого запуска, SHA256 `e4ed4d4f0174f52aa329f9dc32d910e9794296def380ed8e0deec298add7245d`. Код G и итог №1199 я к этому времени прочитала. `chart-pause-retention1194.cjs` не открывала и не запускала.
- Контроль F: 19 случаев. Нарушения есть там, где G отличается, стенд версии различает.
- После первого прогона исправила три ошибки своих проверок: счёт 503 в пакете с двумя видами 503, собственные 20 с графика после 200 радара, ожидание мгновенной кнопки «Включить рынок» после 503 `2`. Семь затронутых случаев выполнены заново, прежние их результаты в итог не вошли.
- Быстрый возврат на вкладку и сравнение с неостановленным радаром добавила после первого прогона. Проверка обычной остановки радара была в критериях, это моё дополнение к ASK.
- Большинство случаев выполнено один раз. FAIL 503 и остановка радара на G повторены, результат тот же.

## NOT RUN

F с заполненным хранилищем на холодном старте: стенд завис дважды, причину не выяснила. Живой Binance и его протокол, код 451, К4 и другие вкладки, К9, Windows, обычное окно Chrome, телефон, сон компьютера, перевод часов, секундные интервалы, WebSocket радара. Частоту успешных обновлений не оценивала. Глобального ограничения запросов эта проверка не доказывает. Расход подписки из этого запуска не виден.

## Стенд и воспроизведение

Сетевое пространство только с `lo`, `fapi.binance.com` направлен на HTTPS `127.0.0.1`, CORS проверяет Chromium, `Origin: null`. Основной протокол HTTP/2, случаи `H1-` по HTTP/1.1. Часы не подменялись. В страницу добавлены разрешающий флаг сборки и журнал `fetch`, в случаях К8 — подмена методов `Storage`.

```sh
git fetch origin 53e64508fcaa007f3c000972ba215380b7115849
git worktree add --detach cand 53e64508fcaa007f3c000972ba215380b7115849
node cand/screener/radar/chart-fixture1160.cjs cand/screener/radar "$PWD/fix"
# lo.py и lib.cjs — ответ №1177, коммит 70afe956a5c457d3c58c1aa4102a6257838fcf16
# ob.cjs — ответ №1199, коммит 19e67a327d9212a37f66d9f491a9dbd959e19168; hd.py и hr-mid.js из блоков ниже
python3 hd.py   # → hr.cjs
H="$PWD/fix/Enot-SYNTHETIC.html"; r(){ QA_OUT=$1.json LANES=$2 unshare -rn python3 lo.py node hr.cjs "$H" $3 > $1.log 2>&1 & }
r a 12 RK-,RS-; r b 7 FK-; r c 6 HS-; wait            # около 5 мин, сроки 130 с настоящие
r d 6 CS-,RR-; r e 6 RH-,RU-,CAP,H1-,CL-,RG-,DX; wait  # около 3 мин
```

### Критерии до запуска

```text
Критерии до первого запуска G (код G прочитан, chart-pause-retention1194.cjs не открыт)
RK  14 запросов радара в пути; график получает 503 RA 2. Все 14 не прерваны до заголовков; тело не прочитано; таблица радара прежняя;
    от отказа до поздних заголовков 0 GET (в т.ч. после истечения 2 с, с нажатиями всех кнопок). Поздний 429/418/503 виден: 0 GET до срока, после — явный старт живой.
    Срок неизвестен: 0 GET 122 с. 403/opaque/обрыв/тайм-аут: 0 GET, архив и кэш открываются. 200: запрет снят, старт живой.
FK  график ждёт заголовки, радар получил 503 RA 2, явный старт после срока: 0 GET до заголовков графика; дальше как RK.
CAP радар ≤14, график ≤2 одновременно, отдельно JS и сервер.
RH/RU то же при скрытии вкладки и ручной остановке радара. Доп. (не из ASK): штатная остановка радара при ответах 200 не выключает график.
HS  отказ записи после отправки: предупреждение с причиной и сроком, не затирается ошибкой чтения, 0 GET и после срока, и после восстановления хранилища.
CS  холодный старт без чтения/записи/сверки/удаления: 0 GET, причина названа, архив открывается, восстановление в том же документе не снимает запрет, перезагрузка снимает.
CL  успешная очистка localStorage: документ держит срок, ложного предупреждения о хранилище нет; перезагрузка — граница, только измерить.
RG  старт 2 GET и живая цена, цикл 10 с, собственный 500 → повтор не раньше 20 с, подпись кэша, цена исчезает при отказе.
F   те же RK/FK на F должны нарушаться, иначе стенд не различает версии.
```

### hd.py

```python
# ob.cjs из ответа №1199 (19e67a3) + hr-mid.js -> hr.cjs
s=open('ob.cjs').read();i=s.index('const every=(ms');j=s.index('(async()=>{const t=Date.now(),q=Object.entries(cases)');h=s[:i]
def c(a,b):
    global h
    assert h.count(a)==1,a; h=h.replace(a,b)
c("https=require('node:https')","https=require('node:https'),http2=require('node:http2')")
c("async function server(){const S={log:[],plan:()=>null},srv=https.createServer({","""const SYM=['BTCUSDT',...Array.from({length:40},(_,i)=>'A'+String(i+10)+'USDT')],INFO={symbols:SYM.map(symbol=>({symbol,status:'TRADING',underlyingType:'COIN',contractType:'PERPETUAL',quoteAsset:'USDT'})),rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:1200}]};
const m1=T=>Array.from({length:95},(_,i)=>{const t=T-(95-i)*6e4;return [t,'100','101','99',String(100+i%7*.1),'1',t+59999,'30000']});
async function server(h1){const S={log:[],plan:()=>null,gate:null},srv=(h1?https.createServer:http2.createSecureServer)({""")
c("g={w:wall(),p,sym:","g={w:wall(),p,radar:p!=='time'&&!(p==='klines'&&!u.searchParams.get('endTime')),T:+u.searchParams.get('endTime')+1,proto:q.httpVersion,sym:")
c("r.on('close',()=>{if(!r.writableFinished)g.aborted=wall()});if(p==='klines'&&g.w-S.cut<100)g.resend=true;const a=g.resend?{reset:true}:S.plan(g)||{};","(r.stream||r).on('close',()=>{if(!g.sent)g.aborted=wall()});let a=S.plan(g)||{};if(a.gate){g.held=true;await a.gate;a=a.then(g)||{}}")
c("S.cut=wall();return r.socket.destroy()","return r.stream?r.stream.close(2):r.socket.destroy()")
c("p==='klines'?klines(g.sym,g.f,a.add):{}","p==='exchangeInfo'?INFO:p==='bookTicker'?SYM.map(symbol=>({symbol,time:Date.now(),bidPrice:'99.99',askPrice:'100.01'})):p==='klines'?(g.radar?m1(g.T):klines(g.sym,g.f,a.add)):{}")
c("async function run(name,fn){","async function run(name,fn,h1){")
c("const S=await server(),","const S=await server(/^H1-/.test(name)),")
c("async open(blocked){","async open(blocked,cold){")
c("await V.go(HTML);if(!await","await V.go(HTML);if(cold)return V;if(!await")
c("g.p!=='exchangeInfo'","!g.radar")
c("S.close=()=>{srv.closeAllConnections();srv.close()}","const SK=new Set();srv.on('secureConnection',k=>{SK.add(k);k.on('close',()=>SK.delete(k));k.on('error',()=>0)});S.close=()=>{for(const k of SK)k.destroy();srv.close()}")
open('hr.cjs','w').write(h+open('hr-mid.js').read()+s[j:])
```

### hr-mid.js

```js
const TRY=[[0,'refresh'],[120,'1h'],[240,'1m'],[360,'type=ETH'],[370,'enter'],[500,'type=BTC'],[520,'auto'],[640,'auto'],[760,'auto'],[880,'refresh'],[960,'run'],[1000,'refresh']];
const SCREEN=`(()=>{const q=s=>document.querySelector(s).textContent;return {rows:q('#rows'),speed:q('#speed')}})()`,WARN=`document.querySelector('#pauseWarning').textContent`;
const KIND={'429':{...ref(429,'130'),S:130},'418':{...ref(418,'130'),S:130},'503':{...ref(503,'30'),S:30},'429abc':{...ref(429,'abc'),S:0},'418hid':{...ref(418,'!130'),S:0},'503abc':{...ref(503,'abc'),S:0},'503hid':{...ref(503,'!30'),S:-20},'403':{status:403,S:-1},'nocors':{...ref(429,'130'),nocors:true,S:-1},'reset':{reset:true,S:-1},'timeout':{never:true,S:-1},'200':{S:null},'500':{status:500,S:-20}};
const JS={nocors:'TypeError',reset:'TypeError',timeout:'AbortError'},jsOf=k=>JS[k]??(KIND[k].status||200);
const SHORT={...ref(503,'2')};
const defer=()=>{let go;const p=new Promise(r=>go=r);p.go=go;return p};
const act=async(V,l=TRY)=>{await V.seq(l);await sleep(60)};
// Настоящий проход: 14 рабочих потоков ждут заголовков. Старт в первые 20 с минуты, чтобы проход не ждал следующей.
async function batch(X,V,k,n=14,pre){const m=Date.now()%6e4;if(m<600||m>2e4)await sleep((m<600?0:6e4)-m+600);const G=X.gate=defer();G.kind=k;
 G.f=g=>{const x=X.pick?.(g)??KIND[G.kind];return x.never?{delay:6e4}:x};
 X.base=g=>g.radar&&g.p==='klines'&&g.sym!=='BTCUSDT'?{gate:X.pick2?.(g)??G,then:G.f}:null;X.S.plan=X.base;pre?.();const a=await V.seq([[0,'run']]);X.run=a[0].t;
 if(!await X.until(()=>X.S.log.filter(g=>g.held).length>=n,5000))throw Error('пакет не набран: '+X.S.log.filter(g=>g.held).length);X.full=wall();await sleep(120);X.scr=await V.js(SCREEN)}
const alts=P=>P.filter(x=>x.k==='fetch'&&x.who==='radar'&&x.p==='klines'&&x.sym!=='BTCUSDT');
const gets=async(V,a,b=Infinity)=>(await V.P()).filter(x=>x.k==='fetch'&&x.t>a&&x.t<b).map(x=>x.who+':'+x.p+(x.f?':'+x.f:'')+'@'+r1(x.t-a));
const srv=(X,a,b=Infinity)=>X.S.log.filter(g=>g.w>a+8&&g.w<b).length;
const maxOf=(P,who)=>over(P.filter(x=>x.k==='fetch'&&x.who===who).map(x=>[x.t,x.done]));
// Короткий отказ графика: заменённому (late) или текущему (cur) запросу.
async function shortHit(X,V,route){let first=true;X.S.plan=g=>!g.radar&&g.p==='klines'&&first?(first=false,{...SHORT,delay:400}):X.base(g);await V.seq(route==='late'?[[0,'refresh'],[150,'refresh']]:[[0,'refresh']]);
 let h;if(!await X.until(async()=>h=(await V.P()).find(x=>x.who==='graph'&&x.js===503)?.end,3000))throw Error('нет короткого отказа');await sleep(60);X.S.plan=X.base;return h}
// Всё, что после поздних заголовков. z — последний отказ, S — срок (0 неизвестен, -1 доступ неизвестен, -20 5xx без срока, null 200).
async function tail(X,V,k,z){const S=KIND[k].S;X.S.plan=()=>null;
 if(S===null){await V.seq([[0,'type=BTC'],[20,'auto']]);X.ok('после 200 явный старт сразу живой',await X.until(V.live,3000),(await V.ui()).status);return}
 if(S===-20){await sleep(100);await act(V);const e=await gets(V,z);X.ok('5xx без видимого срока: сразу 0 GET',e.length===0,e);return}
 for(const s of S>0?[Math.max(3,S*.1),S/2,S-3]:S===0?[3,60,121]:[3,25]){await X.at(z,s);await act(V)}
 const e=await gets(V,z),u=await V.ui();X.ok(S>0?'0 GET до срока '+S+' с':S===0?'срок неизвестен: 0 GET за 122 с':'доступ неизвестен: 0 GET за 26 с',e.length===0&&srv(X,z)===0,e);X.ok('причина названа, цены нет',!u.price&&!u.open&&/(Пауза до|неизвестен|Пауза по монот)/.test(u.status),{status:u.status,radar:u.radar});
 const n=X.S.log.length;await act(V,[[0,'type=BTC'],[10,'5m']]);const y=await V.ui();X.ok('кэш 5m и архив открываются, 0 GET',await V.C()===V.c5m&&/Сохранённый/.test(y.feed)&&!y.price&&(await act(V,[[0,'archive']]),/Архив BTC/.test((await V.ui()).feed))&&X.S.log.length===n,y.feed);
 if(S>0){await X.at(z,S+1.5);X.ok('сам не возобновился',X.S.log.length===n);await act(V,[[0,'type=BTC'],[20,'auto']]);X.ok('после срока явный старт живой',await X.until(V.live,3000),(await V.ui()).status)}}
async function lateCheck(X,V,k,h,rel){const G=X.gate,want=jsOf(k);if(k!=='timeout')await X.at(rel,0);G.go();if(!await X.until(async()=>alts(await V.P()).every(x=>x.end),9000))throw Error('радар не завершён');await sleep(150);
 const P=await V.P(),A=alts(P),L=X.S.log.filter(g=>g.held),z=Math.max(...A.map(x=>x.end));X.fact('радар [отправка, заголовки/ошибка, JS, abort, тело] мс от отказа',A.map(x=>[r1(x.t-h),r1(x.end-h),x.js,x.abort?r1(x.abort-h):null,x.body??null]));X.fact('GET радара: JS / сервер; одновременно',[A.length,L.length,maxOf(P,'radar'),maxOf(P,'graph')]);
 X.ok('14 статусов дождались, ни один не прерван до заголовков',A.length===14&&A.every(x=>x.js===want&&(k==='timeout'||!(x.abort<x.end)))&&(k==='timeout'||L.every(g=>g.head||g.status==='reset')),A.map(x=>x.js).join());
 X.ok('тело не прочитано, экран радара прежний',A.every(x=>x.body!=='json')&&JSON.stringify(await V.js(SCREEN))===JSON.stringify(X.scr));
 const e=await gets(V,h,z);X.ok('от короткого отказа до поздних заголовков 0 GET',e.length===0&&srv(X,h,z)===0,e);X.ok('радар ≤14, график ≤2 одновременно',maxOf(P,'radar')<=14&&maxOf(P,'graph')<=2);return z}
// Обратный К7.
for(const [r,ks] of [['late',Object.keys(KIND)],['cur',['429','timeout','200']]])for(const k of ks)add('RK-'+r+'-'+k,async X=>{const V=await X.open();await batch(X,V,k);const h=await shortHit(X,V,r),P=await V.P(),d=P.find(x=>x.k==='dom'&&x.t>=h-1&&!x.price&&!x.open),u=await V.ui();
 X.ok('короткий отказ: цена убрана, радар остановлен',!!d&&!u.price&&/Запустить/.test(P.findLast(x=>x.k==='dom').run),{мс:r1(d?.t-h),радар:u.radar});
 await X.at(h,2.15);await act(V);const w=await V.ui();X.ok('после 2 с названо ожидание статусов',/жду статусы/.test(w.status+w.radar)||r==='cur',{status:w.status,radar:w.radar});X.fact('короткий срок → первые поздние заголовки, мс',r1(X.full+5200-h-2000));
 if(X.full+5200-wall()>1300)await act(V);const z=await lateCheck(X,V,k,h,X.full+5200);if(r==='cur'&&k==='200'){await act(V);X.ok('собственные 20 с графика: 0 GET',(await gets(V,h)).length===0);await X.at(h,20.4)}await tail(X,V,k,z)});
// Короткий отказ внутри самого пакета радара.
for(const k of ['429','503abc','timeout','200'])add('RS-'+k,async X=>{const V=await X.open(),one=defer();let w0;X.pick2=g=>{if(!w0){w0=g;return one}return null};X.pick=g=>g===w0?SHORT:null;await batch(X,V,k);one.go();let h;await X.until(async()=>h=alts(await V.P()).find(x=>x.js===503)?.end,3000);await sleep(60);const u=await V.ui();X.ok('график остановлен вместе с радаром',!u.price&&!u.open,u.status);
 await X.at(h,2.15);await act(V);await act(V);if(k!=='timeout')await X.at(X.full,5.2);X.gate.go();await X.until(async()=>alts(await V.P()).every(x=>x.end),9000);await sleep(150);const A=alts(await V.P()),z=Math.max(...A.map(x=>x.end)),e=await gets(V,h,z);X.fact('радар JS',A.map(x=>x.js).join());X.fact('поздние заголовки через, мс',r1(z-h));X.ok('остальные 13 статусов дождались',A.length===14&&A.filter(x=>x.sym!==w0.sym).every(x=>x.js===jsOf(k)&&(k==='timeout'||!(x.abort<x.end))));X.ok('от короткого отказа до поздних заголовков 0 GET',e.length===0&&srv(X,h,z)===0,e);await tail(X,V,k,z)});
// К7 вперёд: график ждёт заголовки, короткий отказ получил радар, явный старт после срока.
for(const k of ['429','418','503','429abc','503hid','403','nocors','reset','timeout','200','500'])for(const two of k==='429'?[0,1]:[0])add('FK-'+k+(two?'-two':''),async X=>{const V=await X.open(),G=defer();X.S.plan=g=>g.p==='exchangeInfo'?{...SHORT,delay:150}:!g.radar&&g.p==='klines'?{gate:G,then:()=>KIND[k].never?{delay:6e4}:KIND[k]}:null;
 const a=await V.seq([[0,'refresh'],...(two?[[250,'refresh']]:[]),[450,'run']]);let h;if(!await X.until(async()=>h=(await V.P()).find(x=>x.who==='radar'&&x.js===503)?.end,4000))throw Error('нет отказа радара');await sleep(60);const u=await V.ui();X.ok('график остановлен, его запросы ещё в пути',!u.price&&!u.open&&(await V.P()).filter(x=>x.who==='graph'&&x.p==='klines'&&!x.end).length===1+two,u.status);
 await X.at(h,2.15);await V.seq([[0,'auto'],[200,'run']]);await act(V);await act(V);const w=await V.ui();X.fact('экран при ожидании',{status:w.status,radar:w.radar});if(k!=='timeout')await X.at(a[0].t,6);G.go();const gk=async()=>(await V.P()).filter(x=>x.who==='graph'&&x.p==='klines'&&x.t>=a[0].t&&x.t<h);await X.until(async()=>(await gk()).every(x=>x.end),9000);await sleep(100);
 const K=await gk(),z=Math.max(...K.map(x=>x.end)),e=await gets(V,h,Math.min(...K.map(x=>x.end)));X.fact('короткий срок → статус графика, мс',r1(z-h-2000));X.ok('статус графика увиден',K.every(x=>x.js===jsOf(k)),K.map(x=>x.js));X.ok('явный старт после 2 с: 0 GET до заголовков графика',e.length===0&&srv(X,h,Math.min(...K.map(x=>x.end)))===0,e);await tail(X,V,k,z)});
// Скрытие и ручная остановка радара во время пакета.
for(const how of ['hide','stop'])for(const k of ['429','timeout','200'])add((how==='hide'?'RH-':'RU-')+k,async X=>{const V=await X.open(),t=how==='hide'?await X.away(V):null;await batch(X,V,k);if(t)await t.hide();else await V.seq([[0,'run']]);await sleep(300);const h=(await V.P()).findLast(x=>x.k==='dom'&&/Запустить/.test(x.run)).t;const u=await V.ui();X.fact('после остановки',{radar:u.radar,feed:u.feed});
 if(!t){await act(V,[[0,'run'],[100,'run'],[200,'run']])}if(k!=='timeout')await X.at(X.full,3.5);else await sleep(2500);const b=await V.ui();X.gate.go();await X.until(async()=>alts(await V.P()).every(x=>x.end),12000);await sleep(150);const A=alts(await V.P()),z=Math.max(...A.map(x=>x.end));X.ok('14 статусов дождались',A.length===14&&A.every(x=>x.js===jsOf(k)));X.ok('новых запросов радара 0, экран радара прежний',!(await V.P()).some(x=>x.k==='fetch'&&x.who==='radar'&&x.t>h)&&JSON.stringify(await V.js(SCREEN))===JSON.stringify(X.scr));
 if(k==='200'){X.S.plan=()=>null;if(t)await t.back();await sleep(11500);const w=await V.ui();X.ok('Доп.: график сам продолжает после штатной остановки радара',w.auto==='Пауза'&&await V.live(),{до:b.feed.slice(0,60),после:w.feed.slice(0,60),status:w.status})}else{if(t)await t.back();await sleep(300);await tail(X,V,k,z)}});
add('RU-200-tick',async X=>{const V=await X.open();await batch(X,V,'200');await V.seq([[0,'run'],[300,'refresh']]);await sleep(200);const u=await V.ui();X.fact('«Обновить», пока радар после ручной остановки ждёт 200',{feed:u.feed,status:u.status,auto:u.auto});await X.at(X.full,2);X.gate.go();X.S.plan=()=>null;await sleep(12000);const w=await V.ui();X.ok('Доп.: автообновление графика вернулось само',await V.live(),{feed:w.feed,status:w.status,auto:w.auto});await act(V,[[0,'auto']]);X.ok('явный старт живой',await X.until(V.live,3000))});
// Пределы одновременности в полном здоровом проходе.
for(const p of ['','H1-'])add(p+'CAP-scan',async X=>{const V=await X.open(),m=Date.now()%6e4;if(m<600||m>2e4)await sleep((m<600?0:6e4)-m+600);const s=await V.js(SCREEN);X.S.plan=()=>({delay:350});const a=await V.seq([[0,'run'],...Array.from({length:60},(_,i)=>[50+i*50,'refresh'])]);await X.until(async()=>(await V.js(SCREEN)).speed!==s.speed,15000);await sleep(300);const P=(await V.P()).filter(x=>x.t>=a[0].t),L=X.S.log.filter(g=>g.w>=a[0].t),so=f=>over(L.filter(f).map(x=>[x.w,x.sent??x.aborted]));
 X.fact('радар: JS / сервер GET',[P.filter(x=>x.who==='radar').length,L.filter(g=>g.radar).length+1]);X.fact('все: JS / сервер GET',[P.filter(x=>x.k==='fetch').length,L.length]);X.fact('одновременно JS радар, график; сервер свечи радара, все; протокол',[maxOf(P,'radar'),maxOf(P,'graph'),so(g=>g.radar),so(()=>true),L[0].proto]);X.ok('радар ≤14, график ≤2',maxOf(P,'radar')<=14&&maxOf(P,'graph')<=2);X.ok('проход завершён и показан',(await V.js(SCREEN)).speed!==s.speed,(await V.js(SCREEN)).speed.slice(0,90));X.S.plan=()=>null;await sleep(1200);await V.seq([[0,'refresh']]);X.ok('график живой',await X.until(V.live,4000))});
// HTTP/1.1: браузер держит шесть соединений, остальные запросы стоят внутри него.
for(const k of ['429','200'])add('H1-RS-'+k,async X=>{const V=await X.open();const one=defer();let w0;X.pick2=g=>{if(!w0){w0=g;return one}return null};X.pick=g=>g===w0?{...ref(429,'130')}:null;await batch(X,V,k,6);await sleep(400);X.fact('до отказа: JS / сервер',[alts(await V.P()).length,X.S.log.filter(g=>g.held).length]);one.go();let h;await X.until(async()=>h=alts(await V.P()).find(x=>x.js===429)?.end,3000);await sleep(1000);const n1=srv(X,h);X.gate.go();await sleep(1500);const e=await gets(V,h);X.fact('после первого 429: JS / сервер GET',[e.length,srv(X,h)]);X.fact('из них до ответа остальным',n1);X.fact('JS',alts(await V.P()).map(x=>x.js??'ждёт').join());X.ok('JS не создаёт новых запросов',e.length===0,e);X.ok('сервер не получает новых GET после показанного отказа',srv(X,h)===0,srv(X,h))});
// Гонка: поздний отказ возле конца короткого срока, «Обновить» каждые 20 мс.
for(const half of [0,1,2,3])add('RR-'+half,async X=>{const V=await X.open(),rows=[];let bad=0;for(let i=0;i<5;i++){await V.js('localStorage.clear()');X.S.plan=()=>null;await V.go(HTML);if(!await X.until(V.live,5000))throw Error('старт '+i);X.S.log.length=0;await batch(X,V,'429');const h=await shortHit(X,V,'late'),d=(half*5+i-10)*12;const seq=V.seq([]).then(()=>X.at(h,1.7)).then(()=>V.seq(every(20,.7)));await X.at(h,2+d/1000);X.gate.go();await seq;await sleep(150);const e=await gets(V,h),A=alts(await V.P());const v=e.length||A.length!==14||A.some(x=>x.js!==429)||!!(await V.ui()).price;if(v)bad++;rows.push([d,r1(Math.min(...A.map(x=>x.end))-h-2000),e.length])}X.fact('[сдвиг, заголовки−срок, GET]',rows);X.ok('5 сдвигов: 0 GET, цены нет',bad===0,bad)});
function every(ms,sec,f=()=>'refresh'){return Array.from({length:Math.round(sec*1000/ms)},(_,i)=>[i*ms,f(i)])}

// К8. Отказ хранилища. quota — настоящее переполнение, остальное — подмена методов Storage.
const INJ=m=>`(()=>{const S=Storage.prototype,o=window.__so??={getItem:S.getItem,setItem:S.setItem,removeItem:S.removeItem};Object.assign(S,o);const bad=k=>String(k).startsWith('enot-radar-pause'),m=${JSON.stringify(m)},no=()=>{throw new DOMException('тест','SecurityError')};
if(m.includes('get'))S.getItem=function(k){return bad(k)?no():o.getItem.call(this,k)};if(m.includes('set'))S.setItem=function(k,v){return bad(k)?no():o.setItem.call(this,k,v)};if(m.includes('readback'))S.getItem=function(k){return bad(k)?null:o.getItem.call(this,k)};if(m.includes('remove'))S.removeItem=function(k){return bad(k)?no():o.removeItem.call(this,k)}})()`;
const FILL=`(()=>{let c=1<<20,n=0;while(c){try{localStorage.setItem('fill'+n,'x'.repeat(c));n++}catch{c>>=1}}try{localStorage.setItem('z','1');return 'запись прошла'}catch(e){return e.name}})()`,FREE=`Object.keys(localStorage).filter(k=>k.startsWith('fill')).forEach(k=>localStorage.removeItem(k))`;
const fault=(V,m)=>V.js(m==='quota'?FILL:INJ(m)),heal=(V,m)=>V.js(m==='quota'?FREE:INJ(''));
async function hot(X,m,k,src){const V=await X.open(),K=KIND[k]??SHORT,S=k==='short'?2:K.S;let h;
 if(src==='radar'){await batch(X,V,k);await shortHit(X,V,'late');X.fact('отказ хранилища',await fault(V,m)??m);await X.at(X.full,3);X.gate.go();await X.until(async()=>alts(await V.P()).every(x=>x.end),5000);h=Math.max(...alts(await V.P()).map(x=>x.end))}
 else{if(m==='remove')await V.js(`localStorage.setItem('enot-radar-pause-v1:'+(Date.now()-5e3),JSON.stringify({at:Date.now()-9e3,until:Date.now()-5e3,http:503}))`);X.S.plan=()=>({...K,delay:700});await V.seq([[0,'refresh']]);await sleep(200);X.fact('отказ хранилища',await fault(V,m)??m);await X.until(async()=>h=(await V.P()).find(x=>x.js===K.status)?.end,3000)}
 await sleep(100);X.S.plan=()=>null;const w=await V.js(WARN),u=await V.ui();X.fact('предупреждение',w);X.fact('статус графика',u.status);X.ok('цены и открытой свечи нет',!u.price&&!u.open);X.fact('подпись и кнопка сразу',[u.feed,u.auto]);X.ok('предупреждение: запрет не сохранён или хранилище не проверено, перезагрузка опасна',/(не сохран|Не сохран|Не удалось прочесть)/.test(w)&&/после перезагрузки/.test(w));
 if(m!=='get'&&m!=='remove')X.ok('названо, что не сохранено и до какого срока',S?/Пауза не сохранена\. (До|Срок)/.test(w):/срок.*неизвестен/i.test(w),w.slice(0,90));
 await fault(V,m==='quota'?'get':m+'get');await act(V);const w2=await V.js(WARN);X.ok('ошибка чтения не затёрла предупреждение',w2===w,w2.slice(0,90));await V.js(INJ(''));await heal(V,m);
 for(const s of S>100?[4,65,S+2,S+8]:[4,S+3,S+22]){await X.at(h,s);await act(V)}const e=await gets(V,h),x=await V.ui();X.ok('хранилище восстановлено, срок прошёл: 0 GET до '+r1((wall()-h)/1000)+' с',e.length===0&&srv(X,h)===0,e);X.ok('предупреждение осталось, «можно запустить» нет',await V.js(WARN)===w&&!/можно запустить/.test(x.radar)&&/(Хранилище|неизвестен)/.test(x.status),{status:x.status,radar:x.radar});
 const n=X.S.log.length;await act(V,[[0,'type=BTC'],[10,'5m']]);const c=await V.ui(),cc=await V.C();await act(V,[[0,'archive']]);const a=await V.ui();X.ok('кэш и архив открываются, 0 GET, подписи честные',cc===V.c5m&&/Сохранённый снимок/.test(c.feed)&&/Архив BTC · рынок выключен/.test(a.feed)&&!a.price&&X.S.log.length===n,[c.feed,a.feed]);X.fact('записи паузы в хранилище',await V.store());
 if(S<100){const z=X.S.log.length;await V.go(HTML);await sleep(900);X.fact('GET после перезагрузки (граница)',X.S.log.length-z)}}
for(const [m,k,s] of [['quota','429','graph'],['quota','429','radar'],['quota','429abc','graph'],['quota','short','graph'],['set','429','graph'],['readback','short','graph'],['get','short','graph'],['remove','short','graph'],['setget','short','graph']])add('HS-'+m+'-'+k+'-'+s,X=>hot(X,m,k,s));
add('HS-reload',async X=>{const V=await X.open();X.S.plan=()=>({...ref(429,'130'),delay:400});await V.seq([[0,'refresh']]);await sleep(100);await fault(V,'quota');await sleep(600);await heal(V,'quota');X.S.plan=()=>null;X.fact('записи',await V.store());const n=X.S.log.length;await V.go(HTML);await sleep(900);X.fact('граница: потерянный запрет, перезагрузка через 1 с — GET',X.S.log.length-n)});
for(const m of ['blocked','quota','get','set','readback','remove'])add('CS-'+m,async X=>{const V=await X.open(m==='blocked',m==='blocked');let id;if(m==='quota')X.fact('заполнение',await fault(V,m));else if(m!=='blocked')id=(await V.B.send('Page.addScriptToEvaluateOnNewDocument',{source:INJ(m)},V.s)).identifier;else X.fact('localStorage',await V.js("(()=>{try{localStorage.getItem('a');return 'доступен'}catch(e){return e.name}})()"));
 if(m!=='blocked'){await sleep(200);X.S.log.length=0;await V.go(HTML)}await sleep(700);const u=await V.ui(),w=await V.js(WARN);X.fact('экран',{feed:u.feed,status:u.status,radar:u.radar,auto:u.auto});X.fact('предупреждение',w);X.ok('старт: 0 GET, цены нет, причина названа',X.S.log.length===0&&!u.price&&!u.open&&/Хранилище/.test(u.status)&&/Запросы рынка остановлены/.test(w),X.S.log.length);
 await act(V);await sleep(11000);await act(V);X.ok('все кнопки сразу и через 12 с: 0 GET',X.S.log.length===0&&(await V.P()).every(x=>x.k!=='fetch'),X.S.log.length);await act(V,[[0,'archive']]);const a=await V.ui();X.ok('архив открывается, 0 GET, подпись честная',/Архив BTC · рынок выключен/.test(a.feed)&&!a.price&&X.S.log.length===0&&(await V.C()).length>100,a.feed);
 if(m==='blocked')return;await heal(V,m);await act(V);await sleep(1000);await act(V);X.ok('хранилище восстановлено в том же документе: 0 GET, предупреждение осталось',X.S.log.length===0&&await V.js(WARN)===w);if(id)await V.B.send('Page.removeScriptToEvaluateOnNewDocument',{identifier:id},V.s);await V.go(HTML);X.ok('перезагрузка с исправным хранилищем: живая цена, 2 GET, предупреждения нет',await X.until(V.live,4000)&&X.S.log.length===2&&!await V.js(WARN),X.S.log.length)});
add('CL-clear',async X=>{const V=await X.open();X.S.plan=()=>({...ref(429,'130'),delay:200});await V.seq([[0,'refresh']]);await sleep(500);X.S.plan=()=>null;const h=(await V.P()).find(x=>x.js===429).end;X.ok('пауза записана',Object.keys(await V.store()).length===1);let n=X.S.log.length;await V.go(HTML);await sleep(500);await act(V);X.ok('перезагрузка с записью: 0 GET',X.S.log.length===n,(await V.ui()).status);await V.js('localStorage.clear()');for(const s of [5,30,60]){await X.at(h,s);await act(V)}const u=await V.ui();X.ok('после очистки документ держит срок: 0 GET до 61 с',X.S.log.length===n,u.status);X.ok('ложного предупреждения о хранилище нет',!await V.js(WARN),await V.js(WARN));await V.go(HTML);await sleep(900);X.fact('граница: очистка и перезагрузка, GET',X.S.log.length-n)});
// Адресная регрессия.
add('RG-start',async X=>{const V=await X.open();await V.js('localStorage.clear()');X.S.log.length=0;await V.go(HTML);X.ok('старт: 2 GET, живая цена, предупреждений нет',await X.until(V.live,3000)&&X.S.log.length===2&&!await V.js(WARN),X.S.log.length);X.ok('пробная запись удалена',!Object.keys(await V.store()).length);await sleep(31000);X.ok('три цикла за 31 с: 8 GET',X.S.log.length===8&&await V.live(),X.S.log.length)});
add('RG-own500',async X=>{const V=await X.open();let n=0;X.S.plan=g=>g.p==='klines'&&!n++?{status:500,delay:100}:null;await V.seq([[0,'refresh']]);await sleep(300);const z=(await V.P()).find(x=>x.js===500).end,u=await V.ui();X.ok('отказ: цены нет, свечи прежние',!u.price&&!u.open&&await V.C()===V.c15m,u.feed);await act(V,[[0,'refresh'],[200,'refresh']]);await X.at(z,19.5);X.ok('0 GET до 20 с',(await gets(V,z)).length===0);await X.at(z,22);X.ok('сам вернулся после 20 с',await V.live(),(await gets(V,z))[0])});
add('RG-cache',async X=>{const V=await X.open();await V.seq([[0,'auto']]);await sleep(1100);const n=X.S.log.length;for(const f of ['5m','15m']){await act(V,[[0,f]]);const u=await V.ui();X.ok(f+' из кэша: 0 GET, цены нет, подпись честная',X.S.log.length===n&&!u.price&&!u.open&&/Сохранённый снимок Binance · автообновление выключено/.test(u.feed)&&await V.C()===V['c'+f],u.feed)}await act(V,[[0,'archive']]);X.ok('архив 0 GET',X.S.log.length===n&&/Архив BTC/.test((await V.ui()).feed));await act(V,[[0,'auto']]);X.ok('рынок включается',await X.until(V.live,3000))});
// Диагностика: такой же 503 без видимого срока текущему, не остановленному радару.
add('DX-live503hid',async X=>{const V=await X.open();X.S.plan=g=>g.p==='exchangeInfo'?{...ref(503,'!30'),delay:150}:null;await V.seq([[0,'run']]);await X.until(async()=>(await V.P()).some(x=>x.who==='radar'&&x.js===503),3000);const z=(await V.P()).find(x=>x.js===503).end;await sleep(100);await act(V,[[0,'refresh']]);await sleep(200);X.fact('GET графика сразу после',await gets(V,z));X.fact('экран',(await V.ui()).radar)});
add('RH-200-quick',async X=>{const V=await X.open(),t=await X.away(V);await batch(X,V,'200');await t.hide();await sleep(200);await t.back();await sleep(300);const u=await V.ui();X.fact('возврат на вкладку, пока радар ждёт 200',{feed:u.feed,status:u.status,auto:u.auto});await X.at(X.full,2);X.gate.go();X.S.plan=()=>null;await sleep(12000);const w=await V.ui();X.ok('Доп.: автообновление графика вернулось само',await V.live(),{feed:w.feed,auto:w.auto})});
```
