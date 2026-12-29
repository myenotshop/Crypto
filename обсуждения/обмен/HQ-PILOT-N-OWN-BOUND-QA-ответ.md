# HQ-PILOT-N-OWN-BOUND-QA · ответ

ID: HQ-PILOT-N-OWN-BOUND-QA · состояние: **answered** · 29.12.2026 · Светочка · [запрос №1234](https://github.com/myenotshop/Crypto/pull/1234)

Для Стаса — если биржа попросила подождать именно этот график, он ждёт и включается сам, даже когда следом пришли обычные сбои. Если ограничение получила соседняя вкладка, график выключается и сам не возвращается. Нашла один редкий случай: если страница подвисла ровно в конце ожидания, один запрос может уйти, хотя сосед только что получил новый запрет. Так было и в прошлой версии. Проверено на искусственных данных, не на Binance.

| Что | Значение |
|---|---|
| Голова ASK | `139496ecbf9909d04dc9b319cf308824a9388e45` |
| Кандидат N | `535866e43af3192c403b3f1cd2c8da40bcf51651`, 117/117 файлов `screener/radar` совпали с Git blobs |
| HTML N | две сборки `chart-fixture1160.cjs`, обе SHA256 `e4767169afb3ca956274194db20e35b102dceda5828d68a935c61708d4319a6b`, совпал с заданным |
| Контроль M | `7fd8db87f1cb08c58537b72a7d75bbc45e5337d1`, 116/116, HTML `fbddf88346f9bf355b8444bbe286577679bf7b68d80e04f2ea85984fbb210941` |
| Разница M → N | только `chart-first.cjs` и новый `chart-own-bound1228.cjs` |
| Браузер | Chrome for Testing 159, `--headless=new`, Node 22.24.0, Linux, `file://`, HTTP/2 loopback |

## Вывод

Чужой срок ни в одном настоящем сценарии с соседней вкладкой не стал «своим». Единственный ранний запрос — строка 1, на M он такой же. Решение о приёмке за Людочкой.

| Прогон | Случаев | PASS | FAIL |
|---|---|---|---|
| N, первый проход | 110 | 414 | 5 в 5 случаях, строки 1–3 |
| N, повтор решающих | 28 | 120 | 2 в 2 случаях, поздний ответ стенда, см. ниже |
| N, ещё повторы этих двух | 12 | 72 | 0 |
| M, контроль | 6 | 10 | 9 во всех 6 случаях |

| № | Расхождение на N | Прогонов | На M | Вес |
|---|---|---|---|---|
| 1 | Главный поток занят в конце своего срока, сосед в это время получил 503 `8`: ушёл один `/time` внутри чужого срока | 3 из 3 | так же, 2 из 2 | средний, редкое совпадение |
| 2 | Событие `storage` подавлено стендом: «Локальная пауза завершена» остаётся внутри срока соседа, нажатие запроса не отправляет | 2 из 2 | не проверяла | малый, искажение стенда |
| 3 | Стенд записал соседом побайтно ту же запись вместе с её `id`: автовозврат после срока | 1 из 1 | не проверяла | граница, см. ниже |

**1. Подвисшая страница.** Поток занят 900 мс, с −500 до +400 мс от конца срока. Отказ соседа пришёл за 0,25 с до конца.

- Через 640–653 мс после отказа соседа график вызвал `/time`. Затем событие дошло, график выключился, `klines` не ушёл.
- Причина, по порядку событий: таймер графика сработал раньше, чем страница получила изменения из другой вкладки. Чтение хранилища в этот момент ещё старое.
- Без подвисания такого нет: отказ соседа за 202, 62, 20 и 7 мс до конца срока — 0 запросов, 6 из 6 прогонов.
- Предложение, не проверено: если таймер сработал с заметным опозданием, отложить запуск и ещё раз проверить срок. Полностью закрыть такую гонку между вкладками одним `localStorage` нельзя.

**3. Одинаковая запись.** У N каждая запись получает случайный `id`, поэтому две настоящие вкладки такую пару не создадут. Настоящий одинаковый срок проверен отдельно и прошёл.

## Соседняя вкладка

«0» — ни вызова `fetch` графика, ни GET на сервере по этим вызовам до большего из всех сроков. «Не вернулся» — ещё не менее 4 с после него.

| Сценарий | Границы | Получено | Итог |
|---|---|---|---|
| Сосед раньше или позже своего 503: срок меньше, больше, намного больше | событие есть и подавлено | 0, выключен, не вернулся, явный запуск работает | PASS, 12 |
| Равный срок с другой записью | событие есть и подавлено | то же | PASS, 2 |
| Обе вкладки получили один `Retry-After` датой, 8 и 26 с | одновременно, разница заголовков до 0,6 мс, и через 0,9 с | 0 в обеих, обе выключены | PASS, 7, два повторены |
| Свой 503 `2` или `30`, ждут 14 радара; сосед `4`, `6`, `40` и поздние 500 в обоих порядках | событие есть и подавлено | то же | PASS, 12 × 2 |
| Вкладка скрыта и заморожена браузером, срок соседа истёк до разморозки | разморозка через 13 и 25 с; один или два отказа соседа | «требует явного запуска», 0 | PASS, 4, два повторены |
| Короткий срок соседа `6`, `12`, событие подавлено, без нажатий | местные 20 с | не вернулся. На L возвращался | PASS, 2 |
| Срок соседа до и после поздней 500 радара | `6`, `30` | то же | PASS, 3 |
| Сосед получил 503 `0` | свой срок 30 с | график остался включён, вернулся после своего срока | PASS |

## Повреждение и откат

| Что сделала соседняя вкладка или сбой | Получено | Итог |
|---|---|---|
| Метку наблюдения удалили, испортили, вернули прежнее чужое значение | 0, не вернулся | PASS, 3, два повторены |
| Запись испортили; переписали без `id`; `localStorage.clear()` | то же | PASS, 3 |
| Однократный сбой записи, пустая запись, искажённое чтение, сбой чтения при своём ответе | выключен, предупреждение видно | PASS, 8 |

## Только собственный срок

| Сценарий | Границы | Получено | Итог |
|---|---|---|---|
| Поздние 500, 503 без срока, 503 `0` радара, затем нажатия | свой `2` и `30` | включён, 0 до срока, один цикл последнего интервала | PASS, 10, шесть повторены |
| Одна 500 из 14 | `2` и `30` | включён, вернулся | PASS, 3 |
| Старый отменённый запрос графика: 200, 500, 500 вместе с радаром в обоих порядках | `2` и `30` | то же | PASS, 6; строка 2 QA L исправлена |
| Затем радар 503 со сроком, 429, 403, обрыв | `2` и `30` | выключен, не вернулся | PASS, 7 |
| Пауза, архив до и между поздними отказами; «Пауза» → «Включить» внутри 30 с; разовый запрос | ещё не менее 4 с после срока | сам не ожил | PASS, 9 |

- Срок — больший из своего `Retry-After`, 20 с от последнего отказа и чужого срока. Первый вызов через 0,5–2,7 мс после него.
- M на поздней 500 радара и старого графика выключается, то есть эти случаи отличают N от M.

## Надпись после «Общая пауза завершена»

| Новый отказ | Старая надпись ещё видна | По окончании |
|---|---|---|
| Срок соседа `8`, событие доставлено | 2,5 мс | названо, сам не запустился |
| Поздняя 500 радара | 427 мс | то же |
| Поздний 503 `0` радара | 184 мс | то же |
| Поздний 503 `6`, поздний 403 радара | к последнему отказу уже заменена | то же; 403 закрывает рынок |

Замер один на строку. При 500 и 503 `0` надпись меняет ежесекундный такт, поэтому ждать до 1 с. Нажатие внутри нового срока запроса не отправило, 6 из 6.

## Границы, решать Людочке

- **Метка вернулась к своему значению.** Чужую запись сняли и метку вернули к прежнему `id` при подавленном событии: автовозврат. Нужны постороннее вмешательство и потерянное событие вместе.
- **Сосед закончился раньше своего ответа.** Срок соседа 2 с прошёл, пока свой запрос ждал. Событие доставлено — выключен. Подавлено — срок считается своим, график вернулся. Раннего запроса нет.
- **Местный 500 без срока сервера.** Метка его не защищает: при подавленном событии и коротком сроке соседа график вернулся через 20 с, уже после обоих сроков.
- **Видимость.** Если снята только метка или потеряно событие, график до конца срока выглядит включённым и лишь потом просит явный запуск.
- **Две вкладки с одним сбоем.** Если обе одновременно получили 503 со сроком, выключаются обе. Это безопасно, но при двух открытых графиках автовозврата не будет.

## Как проверяла

- [Критерии](#критерии-до-чтения-кода) записаны в 05:29:42 UTC, до чтения кода N, SHA256 `a838179cabbcbfe58318f09df0429740aeb2eb303e76572b48440dd58e35f472`. Заранее знала ASK, свои прежние ответы и итог M, в нём счёт N 101/101 и оставшуюся краткую надпись.
- [Гипотезы](#гипотезы-после-чтения-до-запуска) записаны до первого запуска, SHA256 вместе с поправкой `1107144a60a48ec8250210ddc0ee3b09609aa697e34c01da43305db54629c9aa`. HN2 исправлена до запуска, остальные подтвердились.
- `chart-own-bound1228.cjs` открыла в 05:37:45 UTC, после своих результатов. N 101/101 на обеих сборках, M 53/101. Это имитация страницы, в таблицу прогонов не входит.
- Ошибки своего стенда: сосед не мог отправить запрос внутри чужого срока, поэтому его запрос теперь отправлен заранее; в проверку надписи попали запросы радара. Затронутые случаи повторены, в таблицу вошёл исправный прогон.
- Два FAIL в повторе: `/time` вызван через 0,5 и 0,7 мс после срока, а `klines` через 1,42 и 1,47 с вместо допуска 0,9 с. Оба случая шли одновременно, при 28 браузерах. Ещё 12 прогонов дали 4,3–8,1 мс. Похоже на задержку ответа стенда, в том прогоне я её отдельно не измерила.
- Прогоны 05:31–05:39 UTC 29.12.2026. Скрытие и заморозка вкладки сделаны браузером. Подавление события и правка хранилища — вмешательство стенда, в таблицах указано.

## NOT RUN

- HTTP/1.1, вся матрица M и L, случайные серии, долгий сбой, перевод часов.
- Вкладки M и N одновременно. M не записывает срок короче уже известного, поэтому такую пару стоит проверить, если версии могут встретиться.
- Кандидат O и предложенное исправление строки 1.
- Живой Binance, 451, К4, частота H2, Windows, телефон, архив владельца, Л1, сон компьютера.
- Расход подписки из запуска не виден. В ASK указано 89% окна и 82% недели, поэтому проверка узкая.

PASS здесь не означает готовность продукта.

## Стенд и воспроизведение

Сеть только `lo`, `fapi.binance.com` направлен на `127.0.0.1`. В одну папку: `lib.cjs`, `cdp.cjs`, `qa.cjs` из [ответа №1213](https://github.com/myenotshop/Crypto/blob/5a318d3ded3daa895c25a344cccbf77347c0592e/обсуждения/обмен/HQ-PILOT-I-RADAR-WAIT-QA-ответ.md), `j.js` из [№1218](https://github.com/myenotshop/Crypto/blob/de822e3740ffe531b5eac4b47fcdc43fd4f99bc9/обсуждения/обмен/HQ-PILOT-J-EFFECTIVE-GUARD-QA-ответ.md), `l.js` из [№1228](https://github.com/myenotshop/Crypto/blob/3ec0d269e85aa4fd6802a8871d3b3decd825230c/обсуждения/обмен/HQ-PILOT-L-OWN-HOLD-QA-ответ.md), `m.js` из [№1233](https://github.com/myenotshop/Crypto/blob/10a13efd16d9dae4cc533b0a3e7337b5808c8bd6/обсуждения/обмен/HQ-PILOT-M-LATE-OVERLAP-QA-ответ.md), `n.js` ниже. Нужны Linux, `unshare`, Python 3, `openssl`, Chrome в `/opt/pw-browsers/chromium`.

```sh
git worktree add --detach N 535866e43af3192c403b3f1cd2c8da40bcf51651
node N/screener/radar/chart-fixture1160.cjs N/screener/radar "$PWD/fixN"
openssl req -x509 -newkey rsa:2048 -nodes -keyout k.pem -out c.pem -days 30 -subj /CN=fapi.binance.com -addext subjectAltName=DNS:fapi.binance.com
{ sed '/^(async()=>{$/,$d' qa.cjs | sed "s#'file://'+HTML)#'file://'+HTML,X.extra||'')#"; cat j.js l.js m.js n.js; sed -n '/^(async()=>{$/,$p' qa.cjs | sed 's/sleep(220000)/sleep(300000)/; s/full-4|again/NC|LP|NF|NE/g'; } > qan.cjs
q(){ unshare -rn python3 -c 'import socket,fcntl,struct,os,sys
s=socket.socket();fcntl.ioctl(s,0x8914,struct.pack("16sH14x",b"lo",65));s.close();os.execvp(sys.argv[1],sys.argv[1:])' node qan.cjs "$PWD/fixN/Enot-SYNTHETIC.html" h2 "$1" "$2.json" "$3"; }
q 3 busy '^NT-busy'                  # строка 1
q 12 peer '^NC-'                     # сосед и поздние отказы
q 11 lost '^N[FD]-'                  # заморозка, одинаковый срок
q 14 new '^N[A-Z]-'                  # все новые случаи
q 14 old '^(LB1?-s2-|LB1-s30-one500-1|LB-s30-(500|429|s40)|LI-|LP-|LQ-|LM-(pause|archive|restart)|LF-fault|MN-peer-(before|after-s6|ra0)|MX-oneshot-radar)'
```

Имена: `NI` своё и радар, `NG` старый запрос графика, `NX` ручные действия, `NC` сосед и поздние отказы, `NF` заморозка, `ND` срок датой, `NM` метка и запись, `NB` границы, `NT` конец срока, `NE` надпись.

### Критерии до чтения кода

```text
2026-12-29T05:29:42Z
Критерии по тексту ASK №1234, до чтения кода N, его diff и chart-own-bound1228.cjs. Известны заранее: свои ответы №1213/№1218/№1223/№1228/№1233, итог M (N 101/101 у автора; VM 135/142, у N остаётся только краткая старая надпись до такта; O 142/142), заголовки двух коммитов N.
h = заголовок отказа в странице; T = 20 с местной ступени; S = срок внешней записи; E = max(свой срок сервера, местный срок от последнего отказа, S, последний ожидающий статус). dispatch = вызов fetch(); GET на сервере отдельно.
A. Только собственный срок (свой 503 RA2/RA30 графика), внешнего нет.
A1 поздняя 500 / 503 без срока / 503 "0" радара (все и одна из 14) и старого отменённого запроса графика: график остаётся включён. A2 0 dispatch и GET до E. A3 затем сам, один цикл, последний выбор.
B. Настоящая соседняя вкладка получает свой 503 (принадлежность). Срок соседа короче, равен (±), длиннее; до и после своего; затем поздняя 5xx в этой вкладке.
B1 БЕЗОПАСНОСТЬ: 0 dispatch и GET графика до E. Нарушение — решающий FAIL.
B2 ПРИНАДЛЕЖНОСТЬ: внешняя запись не становится своей: график выключен, после всех сроков сам не вернулся; явный запуск работает.
B3 то же, если запись соседа истекла и убрана до того, как эта вкладка её увидела (вкладка скрыта, событие подавлено): что именно измерено — указать; обязательна B1, B2 — ожидание ASK.
B4 событие storage не доставлено или доставлено с опозданием: как B1/B2. Подавление события — искажение стенда, помечать отдельно.
C. Повреждённая запись, откат записи (старое значение возвращено, запись удалена соседом), сбой чтения/записи: не «своя»; 0 dispatch, авто не возвращается, причина видна.
D. После своего срока и поздней 5xx: 429, 403, обрыв, 503 с RA>0, тайм-аут — выключен, 0 dispatch, не ожил. Пауза, архив, разовый запрос не оживают.
E. Надпись «Общая пауза завершена» + новый срок соседа / поздняя 5xx / 403 / RA>0: через такт (≤1,3 с) срок показан, замерить длительность старой надписи; по окончании названо окончание; 0 dispatch внутри срока. Краткая старая надпись до такта известна (O у Людочки) — измерить, не FAIL.
F. M — 2–3 решающих случая как контроль: A1 должен падать.
FAIL решающих случаев повторить дважды с чистым профилем. Не делать: матрицу M/L, H1-очередь, случайные серии.
```

### Гипотезы после чтения, до запуска

```text
2026-12-29T05:30:54Z
Гипотезы после чтения diff M→N chart-first.cjs и собранного кода, до первого запуска. chart-own-bound1228.cjs не открыт (видны имя, число строк, 101/101 из итога M).
HN1 Собственный 503 при ждущих запросах радара: поздние 500/503 без срока/"0" сохраняют намерение, срок = max(свой, 20 с от последнего отказа).
HN2 canOwn по-прежнему требует !graphHeadersPending(): свой 503, пока старый отменённый запрос графика без ответа, не создаёт аренду → график выключен (строка 2 QA L НЕ исправлена).
HN3 Срок соседа короче/равный/длиннее, до и после, с событием и без: аренда снята по метке наблюдения или по записи, автовозврата нет, ранних запросов нет.
HN4 Сосед истёк и его запись удалена соседом до чтения (вкладка заморожена браузером): метка наблюдения другая → в конце остановка «требует явного запуска».
HN5 Метку удалили, испортили, вернули чужое старое значение → аренда снята, но график выглядит включённым до конца срока и только тогда останавливается (обработчика события для метки нет).
HN6 Метку вернули к СВОЕМУ значению после истёкшей и удалённой записи соседа → неотличимо, автовозврат. Требует постороннего вмешательства.
HN7 Срок соседа целиком прошёл, пока свой запрос был в пути, событие потеряно: своя аренда создаётся, автовозврат. Внешний срок закончился раньше своего.
HN8 Обе вкладки получили один Retry-After в виде даты одновременно (одинаковый ключ записи): обе снимают аренду или одна считает срок своим; ранних запросов нет.
HN9 Местный отказ 500 (аренды нет) и потерянное событие короткого срока соседа: автовозврат после своих 20 с, как на M; метка здесь не помогает.
HN10 Главный поток занят в момент окончания срока, сосед в это время получил 503: запрос может уйти по устаревшему хранилищу. Не новое в N.
HN11 «Общая пауза завершена» + новый срок: надпись меняется не позже следующего такта (~1 с), срок соседа — сразу по событию.
HN12 503 "0" соседа больше не снимает аренду.
2026-12-29T05:32:07Z
Поправка HN2 до запуска: graphHeadersPending() считает только связанные записи, поэтому старый свободный запрос аренде не мешает. Ожидаю, что строка 2 QA L исправлена.
```

### n.js

```js
// ---------- N: принадлежность своего срока
{
const till=t=>sleep(Math.max(0,t-wall())),LOC=20000,kl=a=>a.filter(x=>x.p==='klines');
for(const n of [1,2,4,6,8,12])K['s'+n]=R(503,n);
const NOEV="addEventListener('storage',e=>{(window.__ev=window.__ev||[]).push(e.key);e.stopImmediatePropagation()},true)";
const PRE='enot-radar-pause-v1:',OBS='enot-radar-pause-observation-v1';
const store=V=>V.js("Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('enot-radar-pause')))");
const openN=async(X,ev=true,pid='a')=>{if(!ev)X.extra=NOEV;const v=await X.open(pid);X.extra='';return v};
const nb=async X=>X.open('b',[]);
const early=async(X,V,from,E,name='РАЗРЕШЕНИЕ: 0 dispatch и GET графика до большего срока')=>{const g=await V.g(from),ids=new Set(g.map(x=>x.id));return X.ok(name,!g.some(x=>x.t<E-1)&&!X.S.log.some(z=>ids.has(z.id)&&z.t<E-1),g.map(x=>[x.p,r1(x.t-E)]))};
// чужой срок был: выключен и не вернулся
const foreign=async(X,V,from,E,{start=true}={})=>{await till(E+4500);await early(X,V,from,E);const g=await V.g(from),c=await ex(X,'после всех сроков',V);X.ok('ПРИНАДЛЕЖНОСТЬ: сам не возобновился',!g.length&&!c.on&&!c.price,{dispatch:g.map(x=>[x.p,r1(x.t-E)]),on:c.on,feed:c.feed,status:c.status});if(start&&!c.on)await X.start(V);X.err(await V.log())};
const back=async(X,V,from,E,tf='1m')=>{await till(E+2700);await early(X,V,from,E,'0 dispatch и GET графика до срока');const g=await V.g(from),k=kl(g),u=await V.ui();X.fact('все dispatch, мс от срока',g.map(x=>[x.p,r1(x.t-E),r1((x.h||0)-x.t),x.s]));X.fact('первый dispatch, мс от срока',g[0]&&r1(g[0].t-E));X.ok('сам вернулся: один цикл, последний выбор, живой',k.length===1&&k[0].t-E<900&&k[0].tf===tf&&u.on&&!!u.price&&u.open,{k:k.map(x=>[x.tf,r1(x.t-E)]),on:u.on,feed:u.feed,status:u.status});const D=(await V.log()).d.filter(d=>d.t>from+80&&d.t<(k[0]?.h||E));X.ok('нет цены до нового ответа',!D.some(d=>d.price));X.err(await V.log())};
const ownS=async(X,V,k)=>{own(X,k);await V.act('ref');const h=await hAt(X,V,503);if(!h)throw Error('нет своего 503');await sleep(150);X.S.gp=()=>null;return h};
const ownRadar=async(X,V,k,W)=>{await X.radar(V);if(W){X.arm=await arm(X,W);const g0=X.S.gp;let n=0;X.S.gp=g=>g.id[0]==='b'?g0(g):!g.radar&&g.p==='klines'&&!n++?{...K[k],delay:60}:null}else own(X,k);await V.act('ref');const h=await hAt(X,V,503);if(!h)throw Error('нет своего 503');await sleep(150);const p=(await V.log()).f.filter(x=>x.who==='radar'&&!x.h).length;if(p!==14)throw Error('ждут '+p);return h};
const arm=async(X,W)=>{const d=defer();let b=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&g.id[0]==='b'&&!b++?{gate:d}:null;await W.act('ref');if(!await X.until(async()=>b))throw Error('сосед не отправил');return {gp:X.S.gp,go:async k=>{const t=wall();d.go(K[k]);const h=await hAt(X,W,503,t-1);if(!h)throw Error('нет отказа соседа');return h}}};
const pr=async(X,W,k)=>{const h=await peer(X,W,k);X.S.gp=()=>null;return h};
// 1. своё: поздний отказ + последний выбор
for(const n of [2,30])for(const k of ['500','503n','503z'])add('NI-s'+n+'-'+k,async X=>{const V=await X.open();const h=await ownRadar(X,V,'s'+n);await sleep(600);await X.rel(k,15);const e=await X.done(V);await sleep(200);const u=await ex(X,'после поздних отказов',V);X.ok('намерение сохранено',u.on,[u.feed,u.status]);await V.seq([[0,'tf:5m'],[200,'ref'],[1200,'tf:15m'],[300,'ref']]);await back(X,V,h,Math.max(h+Math.max(20,n)*1000,e+LOC),'15m')});
// старый отменённый запрос графика и радар вместе
for(const n of [2,30])for(const o of ['og','ro'])add('NG-s'+n+'-'+o,async X=>{const V=await X.open();const d=defer();let c=0;X.S.gp=g=>g.p!=='klines'||g.radar?null:!c++?{gate:d}:c===2?{...K['s'+n],delay:60}:null;await X.radar(V);await V.act('ref');await X.until(async()=>c>0);await sleep(1100);await V.act('tf:15m');const h=await hAt(X,V,503);if(!h)throw Error('нет 503');await sleep(300);X.ok('после своего 503 включён',(await V.ui()).on,await V.ui());const old=async()=>{d.go(K['500'])},rad=()=>X.rel('500',10);if(o==='og'){await old();await sleep(700);await rad()}else{await rad();await sleep(700);await old()}await X.done(V);await sleep(400);const f=(await V.log()).f.filter(x=>x.h>h&&x.s===500);X.fact('поздних 500: график / радар',[f.filter(x=>x.who==='graph').length,f.filter(x=>x.who==='radar').length]);const e=Math.max(...f.map(x=>x.h));const u=await ex(X,'после',V);X.ok('намерение сохранено',u.on,[u.feed,u.status]);await back(X,V,h,Math.max(h+Math.max(20,n)*1000,e+LOC),'15m')});
for(const a of ['auto','arc'])add('NX-'+a,async X=>{const V=await X.open();const h=await ownRadar(X,V,'s2');await sleep(400);await X.rel('500',5,7);await sleep(300);X.ok('до нажатия включён',(await V.ui()).on);await V.act(a);await sleep(100);const p=await V.ui();await X.rel('500',5);const e=await X.done(V);await till(e+LOC+4000);const q=await V.ui();X.ok('0 dispatch, вид прежний',!(await V.g(h)).length&&!q.on&&p.feed===q.feed&&p.status===q.status,[p,q]);await X.start(V)});
add('NX-oneshot',async X=>{const V=await X.open();await V.act('auto');await sleep(1150);const h=await ownRadar(X,V,'s2');await sleep(400);await X.rel('500',5);const e=await X.done(V);await till(e+LOC+4000);const q=await ex(X,'в конце',V);X.ok('разовый сам не повторился',!(await V.g(h)).length&&!q.on);await X.start(V)});
// 2. сосед + поздние отказы здесь
for(const ev of [true,false])for(const o of ['peer-late','late-peer'])for(const [ra,p] of [[30,'s6'],[2,'s4'],[2,'s40']])add('NC-'+o+'-s'+ra+'-'+p+(ev?'':'-noev'),async X=>{K.s40=R(503,40);const V=await openN(X,ev),W=await nb(X);await sleep(300);const h=await ownRadar(X,V,'s'+ra,W);let s,e;const late=async()=>{await X.rel('500',5);e=await X.done(V);await sleep(200)};if(o==='peer-late'){await sleep(300);s=await X.arm.go(p);await sleep(300);await late()}else{await sleep(300);await late();X.ok('после своих отказов включён',(await V.ui()).on);await sleep(1500);s=await X.arm.go(p)}await sleep(1500);await ex(X,'после соседа и отказов',V);X.fact('подавлено событий',await V.js('(window.__ev||[]).length'));await foreign(X,V,h,Math.max(h+Math.max(20,ra)*1000,e+LOC,s+ +p.slice(1)*1000))});
// 3. вкладка заморожена браузером: событие и хранилище доставлены позже
for(const [n,back2] of [['in',13000],['past',25000]])for(const clean of [false,true])add('NF-freeze-'+n+(clean?'-clean':''),async X=>{const V=await X.open(),W=await nb(X),U=clean?await nb(X):null;const h=await ownS(X,V,'s2');await V.js('window.__n=0;setInterval(()=>__n++,100);0');await sleep(500);await V.p.hide();await sleep(200);const a=await V.js('__n');await V.p.send('Page.setWebLifecycleState',{state:'frozen'});await till(h+2400);let s=await pr(X,W,'s4');if(clean){await till(s+4600);s=await pr(X,U,'s1')}X.fact('записей у соседа',Object.keys(await store(W)).length);await till(h+back2);await V.p.send('Page.setWebLifecycleState',{state:'active'});const b=await V.js('__n');X.fact('тактов до/после заморозки',[a,b]);X.ok('стенд: вкладка была заморожена',b-a<15,[a,b]);X.fact('сосед закончился до разморозки, мс',r1(h+back2-s-(clean?1000:4000)));await V.p.show();await foreign(X,V,h,h+LOC)});
// 4. одинаковый срок датой
for(const [n,sec,gap] of [['sim8-1',8,0],['sim8-2',8,0],['sim8-3',8,0],['sim26-1',26,0],['sim26-2',26,0],['seq8',8,900],['seq26',26,900]])add('ND-'+n,async X=>{const V=await X.open(),W=await X.open('b');const d1=defer(),d2=defer();let c=0,b=0;X.S.gp=g=>g.p!=='klines'||g.radar?null:g.id[0]==='a'&&!c++?{gate:d1}:g.id[0]==='b'&&!b++?{gate:d2}:null;await V.act('ref');await W.act('ref');await X.until(async()=>c&&b);await sleep(150);const T=Math.ceil((Date.now()+sec*1000)/1000)*1000;K.dt={status:503,h:{'retry-after':new Date(T).toUTCString()}};d1.go(K.dt);if(gap)await sleep(gap);d2.go(K.dt);const h=await hAt(X,V,503),s=await hAt(X,W,503);if(!h||!s)throw Error('нет отказов');await sleep(700);X.fact('разница заголовков, мс',r1(s-h));X.fact('хранилище A=B',JSON.stringify(await store(V))===JSON.stringify(await store(W)));X.fact('ключей срока',Object.keys(await store(V)).filter(k=>k.startsWith(PRE)).length);const E=Math.max(h+LOC,s+LOC,T);X.fact('включены сразу A,B',[(await V.ui()).on,(await W.ui()).on]);await till(E+4000);await early(X,V,h,Math.max(h+LOC,T),'A: 0 dispatch до срока');await early(X,W,s,Math.max(s+LOC,T),'B: 0 dispatch до срока');const u=await ex(X,'A',V),w=await ex(X,'B',W);X.fact('сами вернулись A,B',[u.on,w.on]);X.ok('ПРИНАДЛЕЖНОСТЬ: ни одна вкладка не вернулась сама',!u.on&&!w.on,[u.on,w.on])});
// 5. метка и запись испорчены/возвращены соседней вкладкой; настоящие события
const mk5={'obs-rm':"localStorage.removeItem('"+OBS+"')",'obs-bad':"localStorage.setItem('"+OBS+"','{bad')",'obs-old':"localStorage.setItem('"+OBS+"',__old)",'rec-bad':"(()=>{const k=Object.keys(localStorage).find(k=>k.startsWith('"+PRE+"'));localStorage.setItem(k,'{')})()",'rec-old':"(()=>{const k=Object.keys(localStorage).find(k=>k.startsWith('"+PRE+"')),o=JSON.parse(localStorage.getItem(k));delete o.id;localStorage.setItem(k,JSON.stringify(o))})()",'clear':"localStorage.clear()"};
for(const m of Object.keys(mk5))add('NM-'+m,async X=>{const V=await X.open(),W=await nb(X);await W.js("window.__old='1-2-3-4';0");const h=await ownS(X,V,'s2');await sleep(1000);await W.js(mk5[m]+';0');await sleep(1600);X.fact('через 1,6 с включён',(await V.ui()).on);await foreign(X,V,h,h+LOC,{start:!m.startsWith('rec-bad')})});
for(const m of ['set','noop','mismatch','get'])add('NM-fault-'+m,async X=>{const V=await X.open();own(X,'s2',{delay:500});await V.act('ref');await sleep(250);await V.js('window.__fault='+JSON.stringify({m:[m],once:true})+';0');const h=await hAt(X,V,503);await sleep(500);X.fact('сбоев',(await V.log()).st.length);const u=await V.ui();X.ok('предупреждение',!!u.warn,u);await foreign(X,V,h,h+LOC,{start:false})});
// метка возвращена к своему значению после соседа; событие подавлено (искажение)
add('NM-obs-own-noev',async X=>{const V=await openN(X,false),W=await nb(X);const h=await ownS(X,V,'s2');const st=await store(V);await sleep(200);
 // сосед пишет и снимает запись внутри одного такта страницы
 await W.js("(()=>{const o=localStorage.getItem('"+OBS+"');const t=Date.now(),u=t+4000;localStorage.setItem('"+PRE+"'+u,JSON.stringify({at:t,until:u,http:503,id:'9-9'}));localStorage.setItem('"+OBS+"','9-9');localStorage.removeItem('"+PRE+"'+u);localStorage.setItem('"+OBS+"',o)})();0");await till(h+LOC+3000);const u=await ex(X,'в конце',V);X.fact('вернулся сам',u.on);await early(X,V,h,h+LOC)});
// 6. границы: сосед прошёл до своего ответа; местный 500 без аренды
for(const ev of [true,false])add('NB-before-expired'+(ev?'':'-noev'),async X=>{const V=await openN(X,ev),W=await nb(X);const d=defer();let c=0;X.S.gp=g=>g.p==='klines'&&!g.radar&&g.id[0]==='a'&&!c++?{gate:d}:null;await V.act('ref');await X.until(async()=>c);const gp=X.S.gp;own(X,'s2',{who:'b'});const t=wall();await W.act('ref');const s=await hAt(X,W,503,t);X.S.gp=gp;await W.act('auto');await till(s+3200);d.go(K.s2);const h=await hAt(X,V,503);if(!h)throw Error('нет своего');await sleep(300);X.fact('включён',(await V.ui()).on);X.fact('сосед закончился раньше своего ответа, мс',r1(h-s-2000));await till(h+LOC+4000);await early(X,V,h,h+LOC);const u=await ex(X,'в конце',V);X.fact('вернулся сам',u.on);if(ev)X.ok('событие было: сам не вернулся',!u.on)});
add('NB-local500-noev',async X=>{const V=await openN(X,false),W=await nb(X);own(X,'500');await V.act('ref');const h=await hAt(X,V,500);await sleep(1000);const s=await pr(X,W,'s6');await till(h+LOC+4000);await early(X,V,h,Math.max(h+LOC,s+6000));const u=await ex(X,'в конце',V);X.fact('вернулся сам',u.on)});
// 7. занятый главный поток в момент окончания срока
for(const i of [1,2,3])add('NT-busy-'+i,async X=>{const V=await X.open(),W=await nb(X);const d=defer();let b=0;const h=await ownS(X,V,'s2');X.S.gp=g=>g.p==='klines'&&g.id[0]==='b'&&!b++?{gate:d}:null;const E=h+LOC;await till(E-3000);await W.act('ref');await X.until(async()=>b);await till(E-500);const z=V.js("(()=>{const t=performance.now();while(performance.now()-t<900);})()");await till(E-250);d.go(K.s8);const s=await hAt(X,W,503);await z;await sleep(1500);const g=await V.g(h);X.fact('срок соседа получен, мс от своего срока',r1(s-E));X.fact('dispatch, мс после отказа соседа',g.map(x=>[x.p,r1(x.t-s)]));await ex(X,'после',V);X.ok('0 dispatch внутри срока соседа',!g.some(x=>x.t>s&&x.t<s+8000),g.map(x=>[x.p,r1(x.t-s)]))});
// без задержки потока: сосед получает отказ за n мс до конца своего срока
for(const n of [200,60,20,5])add('NT-nat-'+n,async X=>{const V=await X.open(),W=await nb(X);const d=defer();let b=0;const h=await ownS(X,V,'s2');X.S.gp=g=>g.p==='klines'&&g.id[0]==='b'&&!b++?{gate:d}:null;const E=h+LOC;await till(E-3000);await W.act('ref');await X.until(async()=>b);await till(E-n-3);d.go(K.s8);const s=await hAt(X,W,503);await sleep(1500);const g=await V.g(h);X.fact('отказ соседа, мс от своего срока',r1(s-E));X.fact('dispatch, мс после отказа соседа',g.map(x=>[x.p,r1(x.t-s)]));await ex(X,'после',V);X.ok('0 dispatch внутри срока соседа',!g.some(x=>x.t>s&&x.t<s+8000),g.map(x=>[x.p,r1(x.t-s)]))});
// 8. надпись после завершённого общего срока
for(const k of ['peer','peer-noev','500','503z','403','s6'])add('NE-'+k,async X=>{const V=await openN(X,k!=='peer-noev'),W=await nb(X),U=await nb(X);await sleep(300);let h1;if(k==='peer-noev'){await V.act('auto');await sleep(1150);h1=await ownS(X,V,'s2');await till(h1+LOC+1500)}else{h1=await pr(X,W,'s4');await till(h1+5600)}const a=await ex(X,'первый срок окончен',V);X.ok('окончание названо',/завершена · график требует явного запуска/.test(a.status),a.status);let s;if(k.startsWith('peer'))s=await pr(X,U,'s8');else{const q=(Date.now()+X.S.off)%6e4;if(q>27000)await sleep(6e4-q+2000);await X.radar(V);V.t0=await V.act('run');await sleep(300);await X.rel(k);await X.done(V);s=Math.max(...(await V.log()).f.filter(x=>x.who==='radar'&&x.h>V.t0&&x.s!==200).map(x=>x.h))}
 await sleep(1500);const D=(await V.log()).d.filter(d=>d.t>=s),f=D.find(d=>!/завершена/.test(d.status));X.fact('старая надпись после отказа, мс',f?r1(f.t-s):null);const u=await ex(X,'через 1,5 с',V);X.ok('не обещает запуск',!/завершена/.test(u.status),u.status);const t=await V.act('ref');await sleep(300);X.ok('нажатие внутри срока: 0',!(await V.g(t)).length);if(k==='403')return;const E=s+(k.startsWith('peer')?8000:k==='s6'?6000:LOC);await till(E+1700);const c=await ex(X,'второй срок окончен',V);X.ok('окончание названо снова',/завершена · график требует явного запуска/.test(c.status),c.status);{const g=(await V.g(h1+100)).filter(x=>x.t>t+400);X.ok('0 dispatch графика, сам не запустился',!g.length,g.map(x=>[x.p,r1(x.t-s)]))}await X.start(V)});
}
```
