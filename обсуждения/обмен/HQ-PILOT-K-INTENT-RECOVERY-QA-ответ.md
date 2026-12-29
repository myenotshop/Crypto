# HQ-PILOT-K-INTENT-RECOVERY-QA · ответ

ID: HQ-PILOT-K-INTENT-RECOVERY-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1220](https://github.com/myenotshop/Crypto/pull/1220)

Для Стаса — график теперь сам возвращается после короткого сбоя сервера, помнит последнюю выбранную монету и интервал, а разовый запрос выполняется один раз. Раньше разрешённого срока программа ничего не отправила. Остался один заметный случай: если сбой застал график как раз во время обновления, он всё ещё выключается, и включать его надо вручную. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `c6b6b98ab611f22a270e4c4702c8df06fc6cbc8f` |
| Кандидат K | `52fe3f13c207803ca0388076648b48545b066cc6`, 114/114 файлов `screener/radar` совпали с Git blobs |
| HTML K | сборка `chart-fixture1160.cjs`, SHA256 `c9e922b1be0ab24a665daa222bbd6c62592dd6073ece785a2371561895bb7786`, совпал с заданным |
| Контроль J | `beb3fa989fd323844ef055ed3a982115e64aa5ac`, HTML `8448ef54082c7f7127eb81e5403c80ef92929da35e123dcadd9298040f113d32` |
| Контроль I | `63a03ea41294811a8c2fb884da5b1a1d8c4af5a5`, HTML `57dc82cdd301365c51ba39fa46ea7c78b2a5dc980176f67cf403ed9046cc2a62` |
| Браузер | Chrome for Testing 159.0.8154.112, `--headless=new`, Node 22.24.0, Linux, `file://`, HTTPS loopback |

## Вывод

Цель K достигнута для графика, у которого в момент сбоя нет своего запроса в пути. Строку 1 ниже стоит исправить до приёмки: в ней возврат, ради которого сделан K, не срабатывает. Обхода запрета не нашла. Решение за Людочкой.

| Прогон | Случаев | PASS | FAIL |
|---|---|---|---|
| K, HTTP/2, новая матрица | 160 | 630 | 16 в 12 случаях, строки 1–3 |
| K, HTTP/1.1, новая матрица | 18 | 94 | 0 |
| K, прежние случаи I и J, HTTP/2 | 25 | 104 | 2: строка 4 и допустимый повтор |
| K, прежние случаи I, HTTP/1.1 | 3 | 10 | 0 |
| J, новая матрица, контроль | 19 | 46 | 33 в 15 случаях |
| I, новая матрица, контроль | 18 | 42 | 32 в 14 случаях |

| № | Расхождение на K | Прогонов с FAIL | На J и I | Вес |
|---|---|---|---|---|
| 1 | Поздняя 5xx радара отменяет запрос графика в пути. Затем приходит его собственная 5xx, и график выключается | 13 из 13 с заданным порядком; 41 из 50 при случайных задержках | тоже выключается, уже от самой 5xx радара | средний |
| 2 | То же без радара: смена интервала отменила запрос, он ответил 500, график выключен | 4 из 4 | так же | средний |
| 3 | «Локальная пауза завершена» остаётся, хотя новая поздняя 500 радара начала ещё 20 с | 3 из 3 | J так же, на I нет | малый |
| 4 | «Поздний отказ сервера · пауза не менее 20 с» остаётся после срока | 5 из 5 | известная строка 6 из QA J | малый |

**1. Запрос в пути.** При настоящем сбое 500 получают и радар, и график, поэтому случай обычный.

- Серия со случайными задержками 80–400 мс: «Обновить», через 20 мс остановка радара, все ответы 500. График выключился в 41 из 50 повторов.
- В 20 повторах записан порядок. Своя 500 позже первой 500 радара — выключен 16 из 16. Раньше — включён 4 из 4.
- Без запроса графика в пути та же серия оставила его включённым 4 из 4.
- То же, когда радар сам остановился после двенадцати ошибок, 3 из 3.
- Причина: `radarLateTemporary` вызывает `cancelGraphJob()`, поздний ответ графика попадает в `graphLateFailure`, а та всегда делает `stopFeed`.
- Предложение, не проверено: для включённого графика и временной 5xx в `graphLateFailure` продлевать местный срок и сохранять намерение, как в `radarLateTemporary`. Это закрыло бы и строку 2. Поздние 403 и действующий внешний срок должны выключать по-прежнему.

**3. Надпись.** Разовый запрос отменён поздней 500, срок прошёл, второй проход радара снова дал позднюю 500. Надпись разрешает запуск, а нажатие отвечает «не менее 18 с». Запроса при этом нет. Причина: `showGraphLocal` для сообщения об окончании ставит `timed=false`, и надпись больше не обновляется.

## Таблица проверок K, HTTP/2

Время от заголовка последней поздней 5xx в странице. «0» — ни вызова `fetch`, ни GET на сервере по этим вызовам.

| Сценарий | Границы | Получено | Итог |
|---|---|---|---|
| Поздняя 500, 503 без срока, 503 `0`; все сразу или одна, а 13 ждут | 20 с, затем обычный цикл 10 с | 0 до срока, один запрос через 0,5–1,8 мс после него, цены до ответа нет | PASS, 7 случаев |
| «Обновить», смена интервала, интервал + «Обновить», «Пауза» → «Включить», ETH, архив → «Включить», уход с вкладки | до и после отказа | возврат с последним выбором | PASS, 16 случаев |
| Две и три поздних подряд, пауза 1,5–2,6 с | срок от последней | один возврат | PASS, 3 случая |
| Второй проход радара через 58 с, снова 500 | два срока | график вернулся оба раза | PASS |
| Своя ступень 40 с, затем поздняя 500 | больший срок | показан и соблюдён больший | PASS |
| Пауза, архив, ввод монеты, ползунок | до отказа, внутри срока, за 70 мс до конца; всего 33 с | 0, вид прежний | PASS, 12 случаев |
| Пауза, архив, скрытие рядом с концом срока | 5 сдвигов от −43 до +37 мс | после действия 0 | PASS, 15 случаев |
| После поздней 500 — 503 `2`, 429, 418, 403, обрыв, 429 со скрытым сроком, тайм-аут | ещё 29 с | выключен с причиной, не ожил | PASS, 7 случаев |
| Запрос был связан с прошедшим сроком; срок соседа до и после отказа | ещё 24–27 с | не ожил, явный старт живой | PASS, 3 случая |
| Однократный сбой чтения и записи хранилища | ещё 25 с | закрыт, предупреждение осталось | PASS, 2 случая |
| Случайные серии по 16 действий с двумя 5xx внутри | 26 серий, в 12 график в конце включён | 0 до срока, затем только последний выбор | PASS |
| Скрытие при ожидающих ответах, возврат, ещё одна 5xx, снова скрытие | 8 ответов ждут | один возврат, интервал сохранён | PASS |
| Отказ в скрытой вкладке; возврат на 5-й и 24-й с | 20 с | внутри срока 0, после срока сразу живой | PASS, 2 случая |
| Архив, архив без данных 3m, сохранённый снимок | поздние 200, 500, 503 `2`, две 5xx | свечи, источник, надписи прежние, 0 | PASS, 5 случаев |

### Разовый запрос при выключенном автообновлении

| Сценарий | Получено | Итог |
|---|---|---|
| ETH M1 и M15, Enter, «Обновить», из архива; шесть нажатий подряд; ETH → BTC 1h | 0 до статусов, затем ровно один `klines` последнего выбора и 12,5 с тишины; «Разовый снимок Binance», живой цены нет | PASS, 7 случаев |
| Отмена архивом, вводом монеты, скрытием, ползунком, сохранённым снимком | 0 и после 200, и после 500, слов ожидания нет | PASS, 10 случаев |
| Исход: 500, 503 `0`, 503 `2`, 429, 403, обрыв, тайм-аут, сбой хранилища, срок соседа | не ожил за 24 с, причина названа; повторное нажатие после конечного срока даёт один ETH M1, при закрытом доступе и действующем сроке — 0 | PASS, 9 случаев |
| Нажат внутри местного срока | «не выполнен», виден остаток, сам не выполнился | PASS |
| Уже отправлен, затем отказ радара или своя 500 | назван невыполненным, не повторён | PASS |
| Переход в автообновление из ожидания | обычный цикл последнего выбора | PASS |

## Сравнение с J и I

- Поздние 500 и 503 `0`, скрытая вкладка, интервал с «Обновить», самостоятельная остановка радара: на J и I график выключен, на K вернулся.
- Разовый ETH M1 во время ожидания: на J и I не выполнен, на K выполнен один раз.
- Прежние проверки на K: своя 500 с поздними ответами, срок соседа, короткий внешний срок, прошедший срок при ожидании, 403, архив — PASS.

## Вызовы и GET

- По HTTP/1.1 после 429 новых вызовов нет. Сервер принял ещё 7 GET, отправленных раньше. Если `time` графика тоже стоял в очереди — 9, из них 1 графика, вызванный за 1112 мс до отказа. Это очередь браузера из 6 соединений.
- Поздние 5xx, две подряд, разовый ETH M1 и отмены по HTTP/1.1 работают так же, как по HTTP/2.

## Замечания без оценки

- Если `klines` графика ушёл до остановки радара, полученный 200 отбрасывается и запрашивается второй раз. Теперь так же и для разового снимка. ASK №1210 это допускал.
- Если запрос в пути из строки 1 не ответит 7 с, график закрывается до перезагрузки страницы, «статус неизвестен». Один прогон.
- Интервал, выбранный во время ожидания, нигде не виден: выделена кнопка показанных свечей.
- У включённого графика «не менее 20 с» не убывает до нажатия. После внешнего срока над графиком остаётся «общая пауза», хотя статус говорит «завершена».
- Тайм-аут разового запроса показан английской фразой `signal is aborted without reason`.

## Как проверяла

- [Критерии](#критерии-до-чтения-кода) записаны в 04:25:50 UTC, до чтения кода K, SHA256 `b6474c2f957169292a8971eaa964b8787ce11c68dc6a67eab342219f506f2352`. Заранее знала ASK, свои ответы №1213 и №1218 и итог J, где назван результат теста K. Точку продолжения J не открывала.
- `chart-intent-recovery1213.cjs` не открывала и не запускала. `chart-pending-radar1213.cjs` увидела в общем diff уже после фиксации критериев, но до гипотез и сценариев.
- [Гипотезы](#гипотезы-после-чтения-до-запуска) записаны до первого запуска, SHA256 `fd84d45dba823a5e9c6b8878191b43e22c827c092a82374cc1cf1fca174c10f9`. HK1–HK6 подтвердились. HK7: радар после отказа ждёт свои обычные 55 с. HK8 не подтвердилась: на J архив тоже не менялся. HK9: лишних запросов нет.
- После первых результатов добавила случайные задержки, случайные серии и переходы, это `k2.js`. Из первых 16 серий только 2 заканчивались включённым графиком, поэтому добавила ещё 10.
- Каждый FAIL строк 1–3 выполнен не менее трёх раз. Большинство PASS получено один раз. В таблице прогонов — первый зачётный прогон, повторы не прибавлены.
- Прогоны 04:29–04:38 UTC 29.12.2026, до 27 браузеров одновременно, процессор свободен более чем на 80%. Часы не подменялись, скрытие вкладки настоящее.

## NOT RUN

- Свой 503 со сроком при ожидающем радаре и гонка часов из QA J: по ASK их ведёт Людочка. На K их не проверяла, правка J → K этот код не меняет.
- Запрос графика в пути по HTTP/1.1.
- Живой Binance, код 451, К4 между процессами, частота H2, Windows, телефон, архив владельца, Л1.
- Перевод часов, сон компьютера, `Retry-After` в виде даты.
- Предложенное исправление. Полная матрица на I и J. Расход подписки из запуска не виден.

PASS здесь не означает готовность продукта.

## Стенд и воспроизведение

Сеть только `lo`, `fapi.binance.com` направлен на `127.0.0.1`. `lib.cjs`, `cdp.cjs`, `qa.cjs` взять из блоков [ответа №1213](https://github.com/myenotshop/Crypto/blob/5a318d3ded3daa895c25a344cccbf77347c0592e/обсуждения/обмен/HQ-PILOT-I-RADAR-WAIT-QA-ответ.md), `j.js` — из [ответа №1218](https://github.com/myenotshop/Crypto/blob/de822e3740ffe531b5eac4b47fcdc43fd4f99bc9/обсуждения/обмен/HQ-PILOT-J-EFFECTIVE-GUARD-QA-ответ.md), `k.js` и `k2.js` ниже. Всё в одну папку. Нужны Linux, `unshare`, Python 3, `openssl`, Chrome в `/opt/pw-browsers/chromium`.

```sh
git worktree add --detach K 52fe3f13c207803ca0388076648b48545b066cc6
node K/screener/radar/chart-fixture1160.cjs K/screener/radar "$PWD/fixK"
openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 30 -subj /CN=fapi.binance.com -addext subjectAltName=DNS:fapi.binance.com
{ sed '/^(async()=>{$/,$d' qa.cjs; cat j.js k.js k2.js; sed -n '/^(async()=>{$/,$p' qa.cjs | sed 's/sleep(220000)/sleep(520000)/; s/full-4|again/hidden|ladder|race|second/g'; } > qak.cjs
q(){ unshare -rn python3 -c 'import socket,fcntl,struct,os,sys
s=socket.socket();fcntl.ioctl(s,0x8914,struct.pack("16sH14x",b"lo",65));s.close();os.execvp(sys.argv[1],sys.argv[1:])' node qak.cjs "$PWD/fixK/Enot-SYNTHETIC.html" "$1" "$2" "$3.json" "$4"; }
q h2 4 s1 '^(KF-inflight-50|KS-selfstop-inflight|KN-)'   # строка 1
q h2 1 s2 '^KF-click-500$'                                # строка 2
q h2 1 s3 '^KD-second-radar-oneshot$'                     # строка 3
q h2 5 all '^K[A-Z]-'                                     # вся новая матрица
```

Имена: `KA` возврат, `KD` несколько отказов, `KX` отмены и внешние причины, `KF` запрос в пути, `KS` радар остановился сам, `KN` случайные задержки, `KC` разовый, `KV` архив и снимок, `KE` скрытая вкладка, `KR` сдвиги у конца срока, `KT` ступень, `KZ` случайные серии.

### Критерии до чтения кода

```text
2026-12-29T04:25:50Z
Критерии по тексту ASK, до чтения кода K, checkpoint J и теста автора. Знакомы: ASK, свои ответы I/J, итог J.
L = местный срок графика, S = внешний срок, E = max. «dispatch» = вызов fetch() страницы; GET на сервере считается отдельно.
A. Поздний отказ радара 500/503 без срока, график активен
A1 Включённый график после местного срока возвращается сам, если внешнего срока нет; нажатий не нужно.
A2 0 dispatch до конца самого позднего местного срока. Два ответа подряд: действует больший, раньше не отправлять.
A3 Возврат запрашивает последние выбранные монету и интервал, а не те, что были при отказе.
A4 Нажатия «Обновить», смена интервала, скрытие вкладки внутри срока не отправляют и не теряют возврат.
A5 503 с Retry-After: 0 ведёт себя как описано надписью; не раньше местного срока.
A6 Нет возврата после: «Остановить», архива, ввода монеты, внешнего срока (503 RA>0, 429, 418), 403/451-класса/обрыва (неизвестно), сбоя хранилища, в том числе если это случилось до, во время и после местного срока.
A7 Пока часть статусов радара ждёт: надпись честная (не обещает автозапуск раньше, чем он возможен), после всех нормальных статусов возврат сам.
B. Свой отказ графика 500/503 при ожидающем радаре: то же A1–A4 (строка 1 QA J исправлена); гонка часов (строка 2) отсутствует.
C. Выбранный интервал во время ожидания/срока
C1 Последний нажатый интервал: выделенная кнопка, заголовок, запрос и свечи совпадают. Нет показа свечей одного интервала под надписью другого.
C2 Разовый запрос ETH M1 (авто выключено), нажатый во время ожидания: после нормальных заголовков ровно один цикл klines ETH 1m, без автообновления; последующих dispatch нет ≥ 12 с.
C3 Несколько нажатий — исполняется только последнее, один раз.
C4 Отмена разового: архив, ввод монеты, скрытая вкладка (или честно отложен), внешний срок, поздний временный отказ (не раньше срока либо отменён с честной надписью), тайм-аут, сбой хранилища. После отмены 0 dispatch и надпись не «жду».
C5 Конечные надписи: после исхода нет «ожидаю/отложен/запрошу», если ничего не произойдёт. Источник и цена: цена не показана как живая при неподтверждённой связи; архив подписан архивом.
D. Два поздних временных отказа последовательно (второй внутри срока и второй после срока первого): срок по большему, возврат один, без двойных циклов.
E. Скрыть и вернуть вкладку, пока ответы ещё ждут: после прихода статусов намерение сохранено либо честно отменено; 0 dispatch до статусов.
F. Архив и сохранённый снимок не меняются поздними событиями (статус, источник, цена, свечи) и не запускают сеть.
Каждый FAIL — не менее 2 повторов с чистым профилем. HTTP/2 основа; HTTP/1.1 отдельно GET из очереди.
```

### Гипотезы после чтения, до запуска

```text
2026-12-29T04:29:49Z
Гипотезы после чтения кода K (и увиденного в общем diff chart-pending-radar1213.cjs), до первого запуска
HK1 Поздняя 500 радара отменяет запрос графика в пути (cancelGraphJob); его собственная поздняя 500/503 идёт в graphLateFailure -> stopFeed: график выключается, автовозврата нет.
HK2 «Локальная пауза завершена · требует явного запуска» остаётся, когда новая поздняя 500 продлила retryAt: showGraphLocal без timed.
HK3 Интервал, выбранный во время ожидания, нигде не виден: aria-pressed и заголовок показывают прежний f.
HK4 У включённого графика надпись «не менее 20 с» не убывает до нажатия.
HK5 После внешнего срока подпись графика остаётся «общая пауза», хотя статус «завершена».
HK6 Разовый klines, ушедший до остановки радара, получит 200 в ожидании, будет отброшен и запрошен снова (2 GET).
HK7 Поздняя 500 не задерживает сам радар, только график.
HK8 Архив + интервал без архивных данных: утечка job на J закрыта на K.
HK9 Сдвиги последнего ответа и скрытия/архива не дают лишнего dispatch.
```

### k.js

```js
// ---------- K: намерение, местный срок после поздней 5xx радара, разовый запрос
{
const BAD=/жду статусы|жду последний|Жду завершения|отложен|Загружаю|Проверяю/;
const kl=async(V,a,b)=>(await V.g(a,b)).filter(x=>x.p==='klines');
const lateAt=(X,V,s,n=1)=>X.until(async()=>{const f=(await V.log()).f.filter(x=>x.who==='radar'&&x.s===s&&x.h>=V.t0).map(x=>x.h).sort((a,b)=>a-b);return f.length>=n?f[n-1]:null},9000,8);
const lastS=async(V,S)=>Math.max(...(await V.log()).f.filter(x=>x.who==='radar'&&S.includes(x.s)&&x.h>=V.t0).map(x=>x.h));
const till=t=>sleep(Math.max(0,t-wall()));
// 0 dispatch и GET графика в (from,to); после to ровно один klines нужной пары, живая цена, нет цены раньше
const back=async(X,V,from,E,{sym='BTCUSDT',tf='1m',lim=900}={})=>{await till(E+3000);const g=await V.g(from),k=g.filter(x=>x.p==='klines'),u=await V.ui(),ids=new Set(g.map(x=>x.id)),s=X.S.log.filter(z=>ids.has(z.id)&&z.t<E);
 X.fact('первый dispatch, мс от конца срока',g[0]&&r1(g[0].t-E));X.ok('0 dispatch и GET графика до конца местного срока',!g.some(x=>x.t<E)&&!s.length,g.map(x=>r1(x.t-E)));
 X.ok('вернулся сам, один цикл ≤'+lim+' мс',k.length===1&&k[0].t-E<lim,{k:k.map(x=>[x.sym,x.tf,r1(x.t-E)]),on:u.on,feed:u.feed,status:u.status});
 X.ok('последний выбор: запрос, заголовок, цена',k.length&&k[0].sym===sym&&k[0].tf===tf&&u.head.startsWith(sym)&&u.price.startsWith(sym)&&u.on&&u.open,{k:k.map(x=>x.sym+x.tf),head:u.head,price:u.price,on:u.on});
 const D=(await V.log()).d.filter(d=>d.t>from+60&&d.t<(k[0]?.h||E));X.ok('нет цены до нового ответа',!D.some(d=>d.price),D.find(d=>d.price));X.err(await V.log())};
const gone=async(X,V,from,to,name)=>{await till(to);const u=await V.ui();await X.zero(V,from,0,name);X.ok('выключен, цены нет',!u.on&&!u.price,u);return u};
const off=async V=>{await V.act('auto');await sleep(1150)};
const slide=V=>V.js("(()=>{const r=document.querySelector('#swRange');r.value=r.max-3;r.dispatchEvent(new Event('input',{bubbles:true}))})()");
// ---- A норма
for(const k of ['500','503n','503z'])for(const p of ['all','pend'])add('KA-'+k+'-'+p,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(500);let e;if(p==='all'){await X.rel(k,5);await X.done(V)}else{await X.rel(k,0,1);await lateAt(X,V,K[k].status);await sleep(300);const u=await ex(X,'13 ждут',V);X.ok('включён, без ложного срока',u.on&&!/Пауза до/.test(u.status),u);await sleep(2500);await X.rel('200',20);await X.done(V)}
 e=await lastS(V,[K[k].status]);await sleep(150);await ex(X,'после поздних',V);await till(e+17000);await ex(X,'за 3 с до срока',V);await back(X,V,V.t0,e+20000);
 await till(e+31500);const c=await kl(V,V.t0);X.ok('дальше обычный цикл 10 с',c.length===2&&c[1].t-c[0].t>9900&&c[1].t-c[0].t<11300,c.map(x=>r1(x.t-e)))});
add('KA-noclick',async X=>{const V=await X.open();await X.pend(V);await sleep(300);await X.rel('500',5);await X.done(V);await back(X,V,V.t0,await lastS(V,[500])+20000)});
for(const [n,s,o] of [['ref',[[0,'ref'],[900,'ref'],[4000,'ref'],[6000,'ref']],{}],['tf',[[0,'tf:5m'],[300,'tf:15m'],[700,'tf:1h']],{tf:'1h'}],['tf-ref',[[0,'tf:15m'],[300,'ref'],[3000,'ref']],{tf:'15m'}],['tf-pause-auto',[[0,'tf:15m'],[300,'auto'],[300,'auto']],{tf:'15m'}],['eth-auto',[[0,'sym:ETH'],[200,'tf:1h'],[200,'auto']],{sym:'ETHUSDT',tf:'1h'}],['arc-auto',[[0,'arc'],[300,'auto']],{}],['vis',[[0,'hide'],[1500,'show'],[1000,'hide'],[500,'show']],{}],['tf-vis',[[0,'tf:15m'],[100,'hide'],[3000,'show']],{tf:'15m'}]])for(const w of ['before','after'])add('KA-act-'+n+'-'+w,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(300);if(w==='before'){await V.seq(s.map(([d,a])=>[Math.min(d,900),a]));await sleep(200)}await X.rel('500',5);await X.done(V);const e=await lastS(V,[500]);if(w==='after'){await sleep(200);await V.seq(s)}await back(X,V,V.t0,e+20000,o)});
// ---- два и три поздних
for(const [n,q] of [['500-503z',['500','503z']],['503z-500',['503z','500']],['three',['500','503n','500']]])add('KD-'+n,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');let e;for(const k of q){await X.rel(k,0,1);await sleep(q.length>2?1500:2600);e=await lastS(V,[500,503]);const u=await V.ui();X.ok('после '+k+' включён',u.on,u)}await X.rel('200',10);await X.done(V);X.fact('сроки, мс от первого',(await V.log()).f.filter(x=>x.who==='radar'&&[500,503].includes(x.s)).map(x=>r1(x.h-e)));await back(X,V,V.t0,e+20000)});
for(const m of ['active','oneshot'])add('KD-second-radar-'+m,async X=>{const V=await X.open();const t0=wall();if(m==='oneshot')await off(V);await X.pend(V);await V.act('ref');await sleep(300);await X.rel('500');await X.done(V);const e=await lastS(V,[500]);X.S.rk=null;await till(e+21500);const a=await ex(X,'после первого срока',V);if(m==='active')X.ok('вернулся первый раз',a.on&&!!a.price,a);
 await till(t0+58500);await X.radar(V);V.t0=await V.act('run');await sleep(200);await X.rel('500');await X.done(V);const e2=await lastS(V,[500]);await sleep(2500);const b=await ex(X,'второй поздний отказ',V);
 if(m==='active')await back(X,V,V.t0,e2+20000);else{X.ok('надпись не говорит «завершена» внутри нового срока',!permit.test(b.status),b.status);const t=await V.act('ref');await sleep(300);X.ok('нажатие внутри срока не отправляет',!(await V.g(t)).length);await ex(X,'после «Обновить»',V)}});
// ---- A6 отмены
for(const [n,f] of [['pause',V=>V.act('auto')],['archive',V=>V.act('arc')],['symbol',V=>V.act('sym:ETH')],['range',slide]])for(const w of ['before','during','edge'])add('KX-'+n+'-'+w,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(300);let t;if(w==='before'){t=wall();await f(V);await sleep(200)}const a0=await V.ui();await X.rel('500',5);await X.done(V);const e=await lastS(V,[500]);if(w==='during'){await sleep(5000);t=wall();await f(V)}if(w==='edge'){await till(e+19930);t=wall();await f(V)}await sleep(60);const a=await V.ui();const z=await gone(X,V,V.t0,e+33000,'0 dispatch и GET после отмены');X.ok('вид не меняется',a.feed===z.feed&&a.head===z.head&&a.status===z.status,[a,z]);if(w==='before')X.ok('поздний отказ не переписал вид',a0.feed===a.feed&&a0.status===a.status,[a0,a]);X.ok('нет слов ожидания',!BAD.test(z.feed+z.status),[z.feed,z.status])});
const ext={s2:R(503,2),'429':0,'418':0,'403':0,net:0,'429u':0,never:0};
for(const k of Object.keys(ext))add('KX-ext-'+k,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(200);await X.rel('500',0,1);await lateAt(X,V,500);await sleep(900);X.ok('до внешнего отказа включён',(await V.ui()).on);const t=wall();if(k!=='never')await X.rel(k);await X.done(V);await sleep(300);const u=await ex(X,'после отказа',V);X.ok('остановлен с причиной',!u.on&&/Пауза до|неизвест|завершена|не менее/.test(u.status),u);const z=await gone(X,V,V.t0,wall()+29000,'0 dispatch, местный и короткий внешний сроки прошли');await ex(X,'в конце',V);X.ok('нет слов ожидания',!BAD.test(z.feed+z.status),[z.feed,z.status])});
add('KX-bound',async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(200);await X.rel('s2',0,1);const h=await lateAt(X,V,503);await till(h+2900);X.ok('выключен внешним сроком',!(await V.ui()).on);await V.seq([[0,'auto'],[200,'ref']]);await X.rel('500');await X.done(V);await sleep(1300);await ex(X,'срок прошёл, поздняя 500',V);const z=await gone(X,V,V.t0,wall()+24000,'0 dispatch: прежний запрос был связан со сроком');X.ok('назван явный запуск',/явного запуска/.test(z.status),z.status);await X.start(V)});
for(const w of ['wait','local'])add('KX-peer-s2-'+w,async X=>{const V=await X.open(),W=await X.open('b',[]);await X.pend(V);await V.act('ref');await sleep(200);if(w==='local'){await X.rel('500',5);await X.done(V);await sleep(1500)}const p=await peer(X,W,'s2');await sleep(200);X.ok('остановлен',!(await V.ui()).on,await V.ui());if(w==='wait'){await X.rel('500');await X.done(V)}const z=await gone(X,V,V.t0,wall()+27000,'0 dispatch после срока соседа');await ex(X,'в конце',V);X.ok('назван явный запуск',/явного запуска/.test(z.status),z.status);await X.start(V)});
for(const m of ['get','set'])add('KX-fault-'+m,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(200);if(m==='get'){await X.rel('500',5);await X.done(V);await sleep(1500);await V.js("window.__fault={m:['get'],once:true}");await V.act('ref')}else{await V.js("window.__fault={m:['set'],once:true}");await X.rel('500',0,1);await sleep(300);await X.rel('503z',0,1);await sleep(300);await X.rel('200');await X.done(V)}await sleep(400);const u=await ex(X,'после сбоя',V);X.fact('сбоев',(await V.log()).st.length);X.ok('остановлен, предупреждение',!u.on&&!!u.warn,u);const z=await gone(X,V,V.t0,wall()+25000,'0 dispatch, сбой был один раз');X.ok('нет слов ожидания',!BAD.test(z.feed+z.status),[z.feed,z.status])});
// ---- запрос графика уже в пути
for(const own1 of ['200','500','503n','503z','403','s5'])add('KF-inflight-'+own1,async X=>{const V=await X.open();await X.radar(V);const d=defer();let n=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&!n++?{gate:d}:null;const t=await V.act('ref');if(!await X.until(async()=>(await kl(V,t)).length))throw Error('нет klines');await sleep(60);V.t0=await V.act('run');await sleep(300);await X.rel('500',5);await X.done(V);const e=await lastS(V,[500]);await sleep(250);X.ok('после поздней 500 радара включён',(await V.ui()).on);d.go(K[own1]);const h=await X.until(async()=>(await V.g(t)).find(x=>x.p==='klines')?.h);await sleep(300);const u=await ex(X,'пришёл свой поздний '+own1,V);X.fact('свой ответ позже радара, мс',r1(h-e));
 if(['403','s5'].includes(own1)){const z=await gone(X,V,V.t0,e+30000,'0 dispatch, закрыт');await ex(X,'в конце',V)}else await back(X,V,V.t0,(own1==='200'?e:Math.max(h,e))+20000)});
for(const own1 of ['200','500'])add('KF-click-'+own1,async X=>{const V=await X.open();const d=defer();let n=0;X.S.gp=g=>g.p==='klines'&&!n++?{gate:d}:null;const t=await V.act('ref');if(!await X.until(async()=>(await kl(V,t)).length))throw Error('нет klines');X.S.gp=g=>g.p==='time'?{delay:700}:null;V.t0=await V.act('tf:15m');await sleep(200);d.go(K[own1]);await sleep(400);X.S.gp=()=>null;await sleep(500);await ex(X,'без радара: смена интервала и поздний '+own1,V);await sleep(24000);const u=await ex(X,'через 24 с',V);X.ok('график включён',u.on&&!!u.price,u)});
// радар сам остановился на 12 ошибках, два ответа поздние
for(const g of ['idle','inflight'])add('KS-selfstop-'+g,async X=>{const V=await X.open();await X.radar(V);const d=defer();if(g==='inflight'){let n=0;X.S.gp=q=>q.p==='klines'&&!q.radar&&!n++?{gate:d}:null;await V.act('ref');await sleep(200)}const t=wall();V.t0=t;await X.rel('500',0,12);X.S.rk=null;await X.until(async()=>/Много ошибок/.test((await V.ui()).radar),4000);X.fact('радар',(await V.ui()).radar);await sleep(400);X.S.rk='500';await X.rel('500');await X.done(V);const e=Math.max(...(await V.log()).f.filter(x=>x.who==='radar'&&x.s===500).map(x=>x.h));await sleep(200);d.go(K['500']);await sleep(300);await ex(X,'после',V);const h=Math.max(e,...(await V.log()).f.filter(x=>x.who==='graph'&&x.s===500).map(x=>x.h));await back(X,V,Math.max(e,h),h+20000)});
// ---- C разовый
const one=async(X,V,from,E,{sym='ETHUSDT',tf='1m',lim=900,quiet=12500,n=1}={})=>{await till(E+quiet);const k=await kl(V,from),u=await V.ui();X.ok('ровно один klines ≤'+lim+' мс',k.length===n&&k[0].t>=E&&k[0].t-E<lim,k.map(x=>[x.sym,x.tf,r1(x.t-E)]));X.ok('последний выбор: запрос и заголовок',k.length&&k.at(-1).sym===sym&&k.at(-1).tf===tf&&u.head.startsWith(sym),{k:k.map(x=>x.sym+x.tf),head:u.head});X.ok('авто выключено, цена не выдана за живую, источник назван',!u.on&&!u.price&&/Разовый снимок Binance/.test(u.feed)&&/Снимок Binance/.test(u.meta)&&u.status==='',u);X.err(await V.log())};
for(const [n,s,o] of [['eth1m',[[0,'sym:ETH'],[60,'tf:1m']],{}],['eth15m',[[0,'sym:ETH'],[60,'tf:15m']],{tf:'15m'}],['enter',[[0,'sym:ETH'],[60,'enter']],{}],['ref',[[0,'sym:ETH'],[60,'ref']],{}],['many',[[0,'sym:ETH'],[60,'tf:1m'],[90,'tf:5m'],[90,'tf:15m'],[300,'tf:1h'],[300,'ref'],[200,'enter']],{tf:'1h'}],['retype',[[0,'sym:ETH'],[60,'tf:1m'],[300,'sym:BTC'],[60,'tf:1h']],{sym:'BTCUSDT',tf:'1h'}],['from-archive',[[0,'arc'],[100,'sym:ETH'],[60,'tf:1m']],{}]])add('KC-'+n,async X=>{const V=await X.open();await off(V);await X.pend(V);await sleep(200);await V.seq(s);await sleep(500);const u=await ex(X,'ждёт',V);X.ok('назван разовый, авто выключено',!u.on&&/Разовый снимок · жду/.test(u.feed),u.feed);X.fact('выбран / нажатая кнопка',[o.tf||'1m',await V.js("document.querySelector('#swPeriods [aria-pressed=true]').dataset.frame"),u.head]);await sleep(900);X.ok('0 dispatch до статусов',!(await V.g(V.t0)).length);await X.rel('200',20);const e=await X.done(V);await one(X,V,V.t0,e,o)});
const cancel={arc:V=>V.act('arc'),sym:V=>V.act('sym:BTC'),hide:V=>V.p.hide(),range:slide,cached:async V=>{await V.act('sym:BTC');await V.act('tf:5m')}};
for(const c of Object.keys(cancel))for(const k of ['200','500'])add('KC-cancel-'+c+'-'+k,async X=>{const V=await X.open();await off(V);await X.pend(V);await V.seq([[100,'sym:ETH'],[60,'tf:1m']]);await sleep(500);await cancel[c](V);await sleep(250);const a=await ex(X,'после отмены',V),c0=await V.js("document.querySelector('#swCanvas').innerHTML");if(c==='hide'){await V.p.show();await sleep(300)}await X.rel(k,10);await X.done(V);await X.zero(V,V.t0,wall()-V.t0+(k==='500'?23000:12500),'0 dispatch и GET');const b=await V.ui();X.ok('вид прежний, без слов ожидания',a.feed===b.feed&&a.status===b.status&&a.head===b.head&&!BAD.test(b.feed+b.status)&&c0===await V.js("document.querySelector('#swCanvas').innerHTML"),[a,b]);X.err(await V.log())});
for(const k of ['500','503z','s2','429','403','net','never','fault','peer'])add('KC-end-'+k,async X=>{const V=await X.open(),W=k==='peer'?await X.open('b',[]):null;await off(V);await X.pend(V);await V.seq([[100,'sym:ETH'],[60,'tf:1m']]);await sleep(500);
 if(k==='fault')await V.js("window.__fault={m:['get'],once:true}");else if(k==='peer'){await peer(X,W,'s2')}else if(k!=='never')await X.rel(k,0,1);
 if(k==='never')await X.done(V);await sleep(400);const a=await ex(X,'исход',V);X.ok('не ждёт и не обещает',!a.on&&!BAD.test(a.feed),a);const e=wall();if(k!=='never'){await X.rel('200',10);await X.done(V)}await sleep(1300);const b=await ex(X,'все статусы пришли',V);X.ok('конечная надпись без ожидания',!BAD.test(b.feed+b.status)&&b.status!=='',[b.feed,b.status]);await X.zero(V,V.t0,wall()-V.t0+24000,'0 dispatch, разовый не ожил');const c=await ex(X,'через 25 с',V);X.ok('в конце надпись верная',!BAD.test(c.feed+c.status)&&!/не менее/.test(c.status),[c.feed,c.status]);
 const t=wall();await V.act('ref');await sleep(1500);const f=await kl(V,t);if(['500','503z','s2','peer'].includes(k))X.ok('явное нажатие: один ETH 1m',f.length===1&&f[0].sym==='ETHUSDT'&&f[0].tf==='1m'&&/Разовый снимок Binance/.test((await V.ui()).feed),[f,(await V.ui()).status]);else X.ok('явное нажатие закрыто',!f.length,f)});
add('KC-local',async X=>{const V=await X.open();await off(V);await X.pend(V);await sleep(200);await X.rel('500',5);await X.done(V);const e=await lastS(V,[500]);await V.seq([[200,'sym:ETH'],[60,'tf:1m']]);await sleep(150);const a=await ex(X,'разовый внутри местного срока',V);X.ok('сказано, что не выполнен, и остаток',/не выполнен/.test(a.feed)&&/не менее \d+ с/.test(a.status),a);await watch(X,V,'остаток',e+20000,e+18700);await till(e+22000);const c=await ex(X,'после срока',V);X.ok('окончание, явный запуск',/явного запуска/.test(c.status),c.status);await X.zero(V,V.t0,wall()-V.t0+5000,'сам не выполнился');const t=wall();await V.act('ref');await one(X,V,t,t)});
for(const own1 of ['200','500'])add('KC-inflight-'+own1,async X=>{const V=await X.open();await off(V);await X.radar(V);const d=defer();let n=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&!n++?{gate:d}:null;const t=wall();await V.seq([[0,'sym:ETH'],[60,'tf:1m']]);if(!await X.until(async()=>(await kl(V,t)).length))throw Error('нет klines');V.t0=await V.act('run');await sleep(300);d.go(K[own1]);await sleep(500);await ex(X,'свой '+own1+' во время ожидания',V);await sleep(700);await X.rel('200',10);const e=await X.done(V);
 if(own1==='200'){await sleep(12500);const k=await kl(V,t),u=await V.ui();X.fact('klines всего, мс от последнего статуса',k.map(x=>[x.sym,x.tf,r1(x.t-e)]));X.ok('снимок показан, не больше одного повтора',k.length<=2&&/Разовый снимок Binance/.test(u.feed)&&u.head.startsWith('ETHUSDT')&&!u.on,u)}else{await X.zero(V,V.t0,wall()-V.t0+23000,'0 dispatch');const u=await ex(X,'через 23 с',V);X.ok('без слов ожидания',!BAD.test(u.feed+u.status),u)}});
add('KC-inflight-radar500',async X=>{const V=await X.open();await off(V);await X.radar(V);const d=defer();let n=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&!n++?{gate:d}:null;const t=wall();await V.seq([[0,'sym:ETH'],[60,'tf:1m']]);if(!await X.until(async()=>(await kl(V,t)).length))throw Error('нет klines');V.t0=await V.act('run');await sleep(300);await X.rel('500',5);await X.done(V);d.go({});await sleep(500);const e=await lastS(V,[500]);const a=await ex(X,'отменён поздней 500 радара',V);X.ok('назван невыполненным',/не выполнен/.test(a.feed),a);await till(e+22000);const c=await ex(X,'после срока',V);X.ok('окончание',/явного запуска/.test(c.status),c);await X.zero(V,V.t0,0);const q=wall();await V.act('ref');await one(X,V,q,q)});
for(const k of ['403','kill','never','500'])add('KC-own-'+k,async X=>{const V=await X.open();await off(V);let n=0;X.S.gp=g=>g.p==='klines'&&!n++?(k==='never'?{never:true}:k==='kill'?{kill:true}:K[k]):null;const t=wall();await V.seq([[0,'sym:ETH'],[60,'tf:1m']]);await sleep(k==='never'?8200:900);const a=await ex(X,'исход',V);X.ok('назван невыполненным, причина есть',/не выполнен/.test(a.feed)&&a.status!==''&&!BAD.test(a.status)&&!a.price,a);await sleep(12000);X.ok('повтора нет',(await kl(V,t)).length===1);if(k==='500'){await sleep(10000);await ex(X,'через 23 с',V)}});
// ---- архив без данных интервала, F
for(const k of ['200','500','s2'])add('KV-arcmiss-'+k,async X=>{const V=await X.open();await X.pend(V);await V.seq([[100,'arc'],[150,'tf:3m']]);await sleep(200);const a=await ex(X,'архив, 3m нет',V),c0=await V.js("document.querySelector('#swCanvas').innerHTML");await X.rel(k,5);await X.done(V);await X.zero(V,V.t0,wall()-V.t0+23500,'0 dispatch');const b=await V.ui();X.ok('архив не изменён',a.feed===b.feed&&a.status===b.status&&a.head===b.head&&a.meta===b.meta&&c0===await V.js("document.querySelector('#swCanvas').innerHTML"),[a,b])});
for(const v of ['arc','cache'])add('KV-'+v+'-two',async X=>{const V=await X.open();await X.pend(V);await V.seq(v==='arc'?[[100,'arc']]:[[100,'auto'],[1100,'tf:5m']]);await sleep(200);const a=await ex(X,'вид',V),c0=await V.js("document.querySelector('#swCanvas').innerHTML");await X.rel('500',0,1);await sleep(1500);await X.rel('503z',0,1);await sleep(300);await X.rel('200');await X.done(V);await X.zero(V,V.t0,wall()-V.t0+23500,'0 dispatch');const b=await V.ui();X.ok('вид не изменён',a.feed===b.feed&&a.status===b.status&&a.head===b.head&&a.meta===b.meta&&c0===await V.js("document.querySelector('#swCanvas').innerHTML"),[a,b])});
add('KV-tf-arc-auto',async X=>{const V=await X.open();await X.pend(V);await V.seq([[100,'tf:1h'],[200,'arc']]);await sleep(150);const a=await V.ui();await V.act('auto');await sleep(200);await X.rel('200');const e=await X.done(V);await sleep(2500);const k=await kl(V,V.t0),b=await V.ui();X.fact('архив / потом рынок',[a.head,b.head]);X.ok('загружен показанный в архиве интервал',k.length===1&&a.head.split('·')[1]===b.head.split('·')[1]&&b.on,k)});
// ---- E видимость
add('KE-hide-partial',async X=>{const V=await X.open();await X.pend(V);await V.act('tf:15m');await sleep(200);await V.p.hide();await sleep(200);await X.rel('200',5,5);await X.rel('500',0,1);await sleep(700);await V.p.show();await sleep(400);const u=await ex(X,'вернулись, 8 ждут',V);X.ok('включён',u.on,u);await sleep(800);await X.rel('503z',0,1);await sleep(500);await V.p.hide();await sleep(200);await V.p.show();await sleep(200);await X.rel('200',10);await X.done(V);await back(X,V,V.t0,await lastS(V,[500,503])+20000,{tf:'15m'})});
add('KE-hidden-late',async X=>{const V=await X.open();await X.pend(V);await V.p.hide();await sleep(300);await X.rel('500',5);await X.done(V);const e=await lastS(V,[500]);await sleep(5000);await V.p.show();await sleep(200);await ex(X,'возврат на 5-й с',V);await back(X,V,V.t0,e+20000)});
add('KE-hidden-past',async X=>{const V=await X.open();await X.pend(V);await V.p.hide();await sleep(300);await X.rel('500',5);await X.done(V);const e=await lastS(V,[500]);await till(e+24000);await X.zero(V,V.t0,0,'скрытая вкладка: 0 dispatch 24 с');const t=wall();await V.p.show();await sleep(1500);const k=await kl(V,t),u=await V.ui();X.ok('возврат: один цикл, живой',k.length===1&&u.on&&!!u.price,u)});
add('KE-runhide',async X=>{const V=await X.open();await X.radar(V);V.t0=wall();await V.p.hide();await sleep(300);await V.p.show();await sleep(300);await X.rel('500',30);await X.done(V);await back(X,V,V.t0,await lastS(V,[500])+20000)});
// ---- гонка: отмена рядом с концом местного срока
for(const a of ['auto','arc','hide'])for(const d of [-40,-8,0,8,40])add('KR-'+a+d,async X=>{const V=await X.open();await X.pend(V);await V.act('ref');await sleep(200);await X.rel('500');await X.done(V);const e=await lastS(V,[500]);await till(e+20000+d-4);if(a==='hide')await V.p.hide();else await V.act(a);await sleep(80);const l=await V.log(),t=a==='hide'?l.a.findLast(x=>x[1]==='vis:hidden')[0]:l.a.findLast(x=>x[1]===a)[0];X.fact('действие, мс от срока',r1(t-e-20000));X.fact('ушло раньше',(await V.g(V.t0,t)).map(x=>[x.p,r1(x.t-e-20000)]));await X.zero(V,t,12000,'0 dispatch после действия')});
}
```

### k2.js

```js
// ---------- K2: добавлено после первых результатов
{
const till=t=>sleep(Math.max(0,t-wall()));
const outage=(X,lo,hi)=>{X.S.plan=g=>({status:500,delay:lo+Math.random()*(hi-lo)})};
// естественная гонка: сервер отвечает 500 всем с обычной задержкой, без ручных задержек
for(let i=1;i<=6;i++)add('KN-outage'+i,async X=>{const V=await X.open();const r=[];const plan=X.S.plan;for(let q=0;q<5;q++){X.S.plan=plan;X.S.held=[];X.S.rk=null;await V.js('localStorage.clear()');await V.p.send('Page.reload');await sleep(300);if(!await V.live())throw Error('нет живого');await sleep(1100);await X.radar(V);outage(X,80,400);await V.act('ref');await sleep(20);V.t0=await V.act('run');for(const h of X.S.held)setTimeout(()=>h.go('500'),80+Math.random()*320);await X.done(V);await sleep(700);const u=await V.ui();r.push(u.on?'вкл':'выкл');const L=(await V.log()).f,rs=Math.min(...L.filter(x=>x.who==='radar'&&x.s===500).map(x=>x.h)),gs=L.filter(x=>x.who==='graph'&&x.s===500).map(x=>x.h)[0];(X.ord||=[]).push([u.on?'вкл':'выкл',r1(gs-rs),u.status.slice(0,60)])}X.fact('свой 500 позже первого 500 радара, мс',X.ord);
 X.fact('после сбоя',r.join(' '));X.ok('график ни разу не выключился',!r.includes('выкл'),r.join(' '))});
add('KN-normal-latency',async X=>{const V=await X.open();const r=[];const plan=X.S.plan;for(let q=0;q<4;q++){X.S.plan=plan;X.S.held=[];X.S.rk=null;await V.js('localStorage.clear()');await V.p.send('Page.reload');await sleep(300);if(!await V.live())throw Error('нет живого');await sleep(1100);await X.radar(V);outage(X,80,400);V.t0=await V.act('run');for(const h of X.S.held)setTimeout(()=>h.go('500'),80+Math.random()*320);await X.done(V);await sleep(700);r.push((await V.ui()).on?'вкл':'выкл')}X.ok('без запроса графика в пути всегда включён',!r.includes('выкл'),r.join(' '))});
add('KF-inflight-never',async X=>{const V=await X.open();await X.radar(V);let n=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&!n++?{never:true}:null;const t=await V.act('ref');await X.until(async()=>(await V.g(t)).some(x=>x.p==='klines'));V.t0=await V.act('run');await sleep(300);await X.rel('500',5);await X.done(V);await sleep(8000);await ex(X,'свой запрос не ответил 7 с',V);await sleep(16000);await ex(X,'через 24 с',V);await V.act('ref');await sleep(500);await ex(X,'после «Обновить»',V)});
add('KT-ladder40',async X=>{const V=await X.open();own(X,'500',{times:2});await V.act('ref');const a=await hAt(X,V,500);await sleep(20500);const h=await hAt(X,V,500,a);if(!h)throw Error('нет ступени 40');const E=h+40000;await X.radar(V);V.t0=await V.act('run');await sleep(200);await X.rel('500',5);await X.done(V);await sleep(200);const u=await ex(X,'после поздней 500',V);await watch(X,V,'надпись',E,wall()+1500);await till(E+1500);const k=(await V.g(h)).filter(x=>x.p==='klines');X.ok('один цикл сразу после 40 с',k.length===1&&k[0].t>=E&&k[0].t-E<900,k.map(x=>r1(x.t-E)));X.ok('включён',(await V.ui()).on)});
add('KC-to-auto',async X=>{const V=await X.open();await V.act('auto');await sleep(1150);await X.pend(V);await V.seq([[100,'sym:ETH'],[60,'tf:15m'],[300,'auto']]);await sleep(300);X.ok('включён',(await V.ui()).on);await X.rel('200',10);await X.one(V,{sym:'ETHUSDT',tf:'15m'})});
for(const c of ['hide','arc'])add('KC-quiet-'+c,async X=>{const V=await X.open();await V.act('auto');await sleep(1150);X.S.gp=g=>({delay:500});const t=wall();await V.seq([[0,'sym:ETH'],[30,'tf:1m'],[120,'tf:15m'],[120,'tf:1h']]);await sleep(150);const a=await ex(X,'короткая пауза',V);if(c==='hide'){await V.p.hide();await sleep(150)}else await V.act('arc');const q=wall();const b=await ex(X,'после отмены',V);if(c==='hide'){await sleep(300);await V.p.show()}await X.zero(V,q,9000,'0 dispatch после отмены');const z=await V.ui();X.ok('без слов ожидания',!/жду|Жду|Загружаю/.test(z.feed+z.status),z)});
add('KR-radar-restart',async X=>{const V=await X.open();await X.pend(V);await sleep(200);await X.rel('500');await X.done(V);const e=Math.max(...(await V.log()).f.filter(x=>x.who==='radar'&&x.s===500).map(x=>x.h));await sleep(300);await V.act('run');await sleep(300);const u=await V.ui();X.fact('радар сразу после поздних 500',[u.run,u.radar])});
const rnd=s=>()=>(s=Math.imul(s^s>>>15,2246822519)+0x6D2B79F5|0,((s^s>>>13)>>>0)/4294967296);
for(let sd=1;sd<=26;sd++)add('KZ-rand'+sd,async X=>{const V=await X.open(),R1=rnd(sd*7919+5),pick=a=>a[Math.floor(R1()*a.length)];for(let i=0;i<5;i++)R1();await X.pend(V);await V.act('ref');let vis=true,req='1m',sym='BTC',e=0,rel=0;const s=[];
 for(let i=0;i<16;i++){if(i===5||i===10){const k=pick(['500','503z','503n']);await X.rel(k,0,1);rel++;s.push('ОТВЕТ '+k)}let a=pick(['auto','auto','arc','tf:5m','tf:15m','tf:1h','ref','sym:ETH','sym:BTC','enter','hide','show','auto']);if(a==='hide'&&!vis||a==='show'&&vis)a='auto';if(a==='hide')vis=false;if(a==='show')vis=true;await sleep(20+R1()*200);if(a==='hide')await V.p.hide();else if(a==='show')await V.p.show();else await V.act(a);if(a.startsWith('tf:'))req=a.slice(3);if(a==='arc'){req=await V.js("document.querySelector('#swPeriods [aria-pressed=true]').dataset.frame");sym='BTC'}if(a.startsWith('sym:'))sym=a.slice(4);s.push(a)}
 if(sd>16){if(!vis)await V.p.show();await sleep(150);if(!(await V.ui()).on)await V.act('auto')}
 await sleep(100);const u=await V.ui(),want=u.on&&u.vis==='visible';X.fact('последовательность',s.join(', '));const last=rel?Math.max(...(await V.log()).f.filter(x=>x.who==='radar'&&[500,503].includes(x.s)).map(x=>x.h)):0;await X.rel('200');const d=await X.done(V);await till(last+20000-30);X.ok('0 dispatch и GET до '+'конца местного срока',!(await V.g(V.t0)).length,(await V.g(V.t0)).map(x=>[x.p,r1(x.t-last)]));await till(last+23500);const k=(await V.g(V.t0)).filter(x=>x.p==='klines'),z=await V.ui();X.fact('ожидалось',{want,sym,req,on:u.on,vis:u.vis});X.fact('klines',k.map(x=>[x.sym,x.tf,r1(x.t-last)]));X.ok(want?'один цикл последнего выбора':'0 dispatch',want?k.length===1&&k[0].sym===sym+'USDT'&&k[0].tf===req:!(await V.g(V.t0)).length,k.map(x=>[x.sym,x.tf,r1(x.t-last)]));X.ok('включённость не изменилась',z.on===u.on,[u,z]);X.ok('нет вечного ожидания',!/жду|Жду|Загружаю/.test(z.feed+z.status),[z.feed,z.status]);X.err(await V.log())});
}
```
